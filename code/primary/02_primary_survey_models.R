args<-commandArgs(FALSE);s<-sub('^--file=','',args[grepl('^--file=',args)]);if(length(s))setwd(dirname(dirname(normalizePath(s))))
.libPaths(c(normalizePath('../../work/Rlibrary'),.libPaths()));library(survey);options(survey.lonely.psu='adjust')
prep<-function(d){for(v in c('elegible','basal_completo','analisis'))d[[v]]<-!is.na(d[[v]])&tolower(as.character(d[[v]]))=='true';for(v in c('sexo','region','area','educ_cuidador10','ingreso_grupo10','lectura'))d[[v]]<-factor(d[[v]]);d}
d<-prep(read.csv('datos/base.csv'));fr<-prep(read.csv('datos/panel4.csv'));a<-subset(d,analisis);pool<-subset(d,basal_completo)
f1<-tvip_est24~lectura+libros+adultos+edad_meses12+I(edad_meses12^2)+sexo+region+area+educ_cuidador10+ingreso_grupo10+edad_cuidador10+tam_hogar10
f2<-update(f1,.~.+tvip12+I(tvip12^2));terms<-c('lectura2','lectura3','lectura4','libros');rows<-list()
rob<-function(m){X<-model.matrix(m);w<-weights(m);if(is.null(w))w<-rep(1,nrow(X));B<-solve(crossprod(X,X*w));z<-w*residuals(m)/(1-hatvalues(m));B%*%crossprod(X,X*as.numeric(z^2))%*%B}
record<-function(m,name,sv=FALSE){if(sv){V<-vcov(m);ci<-confint(m);df<-m$df.residual}else{V<-rob(m);df<-df.residual(m);se<-sqrt(diag(V));ci<-cbind(coef(m)-qt(.975,df)*se,coef(m)+qt(.975,df)*se)};for(t in terms){b<-coef(m)[t];se<-sqrt(V[t,t]);rows[[length(rows)+1]]<<-data.frame(modelo=name,termino=t,n=nobs(m),b=b,se=se,li=ci[t,1],ls=ci[t,2],p=2*pt(-abs(b/se),df))}}
des<-svydesign(ids=~1,strata=~estrato,weights=~f_exp_10121724,data=fr)
s1<-svyglm(f1,subset(des,analisis));s2<-svyglm(f2,subset(des,analisis));record(s1,'M1 ponderado',TRUE);record(s2,'M2 ponderado',TRUE)
record(lm(f2,a),'M2 sin ponderar HC3')
record(svyglm(update(f2,tvip24~.),subset(des,analisis)),'Puntaje bruto ponderado',TRUE)
record(svyglm(update(f2,.~.+tvip17+I(tvip17^2)),subset(des,analisis&!is.na(tvip17))),'Ajuste TVIP 2017 ponderado',TRUE)
joint<-regTermTest(s2,~lectura);capture.output(joint,file='tablas/contraste_lectura.txt')
# Seleccion: estimacion en participantes basales completos, incluyendo no seguidos.
fsel<-update(f2,observado~.)
ipw<-function(dat,details=FALSE){g<-glm(fsel,dat,family=binomial());prob<-predict(g,type='response');o<-dat$observado==1;w<-mean(o)/prob[o];cuts<-quantile(w,c(.01,.99));w<-pmax(cuts[1],pmin(cuts[2],w));dd<-dat[o,];dd$w<-w;m<-lm(f2,dd,weights=w);if(details)return(list(model=m,prob=prob,w=w,cuts=cuts));coef(m)[terms]}
fit<-ipw(pool,TRUE);set.seed(20260923);B<-1000;boot<-matrix(NA_real_,B,length(terms),dimnames=list(NULL,terms))
for(k in seq_len(B)){boot[k,]<-tryCatch(ipw(pool[sample.int(nrow(pool),replace=TRUE),]),error=function(e)rep(NA_real_,length(terms)));if(k%%50==0)cat('Bootstrap',k,'/',B,'\n')}
stopifnot(sum(complete.cases(boot))>=.95*B)
for(t in terms){ci<-quantile(boot[,t],c(.025,.975),na.rm=TRUE);rows[[length(rows)+1]]<-data.frame(modelo='IPW seleccion bootstrap',termino=t,n=nobs(fit$model),b=coef(fit$model)[t],se=sd(boot[,t],na.rm=TRUE),li=ci[1],ls=ci[2],p=NA_real_)}
res<-do.call(rbind,rows);rownames(res)<-NULL;res$p_holm<-NA_real_;ix<-res$modelo=='M2 ponderado';res$p_holm[ix]<-p.adjust(res$p[ix],'holm');write.csv(res,'tablas/modelos.csv',row.names=FALSE)
write.csv(boot,'tablas/bootstrap_coeficientes.csv',row.names=FALSE)
write.csv(data.frame(n_pool=nrow(pool),n_observado=nrow(a),prob_min=min(fit$prob),prob_p01=quantile(fit$prob,.01),prob_mediana=median(fit$prob),prob_p99=quantile(fit$prob,.99),prob_max=max(fit$prob),peso_min=min(fit$w),peso_max=max(fit$w),ESS=sum(fit$w)^2/sum(fit$w^2),bootstrap_validos=sum(complete.cases(boot))),'tablas/seleccion_ipw.csv',row.names=FALSE)
write.csv(aggregate(cbind(tvip12,libros,adultos,edad_meses12)~observado,pool,mean),'tablas/seleccion_medias.csv',row.names=FALSE)
# Distribuciones por exposicion y descriptivos ponderados del dominio.
write.csv(as.data.frame(table(a$lectura,a$libros)),'tablas/frecuencias_exposiciones.csv',row.names=FALSE)
capture.output(svymean(~tvip_est24+libros+adultos+lectura,subset(des,analisis)),file='tablas/descriptivos_ponderados.txt')
write.csv(data.frame(estratos=length(unique(fr$estrato)),n_marco=nrow(fr),n_dominio=sum(fr$analisis),df_diseno=degf(subset(des,analisis))),'tablas/diseno.csv',row.names=FALSE)
capture.output(sessionInfo(),file='tablas/sessionInfo.txt')
forest<-function(){rr<-subset(res,modelo=='M2 ponderado');par(mar=c(5,12,4,2));plot(rr$b,4:1,xlim=range(c(rr$li,rr$ls,0))+c(-.4,.4),ylim=c(.5,4.5),yaxt='n',ylab='',xlab='Diferencia de puntaje estandar TVIP 2024 (IC 95%)',main='Lectura compartida, libros y vocabulario adolescente',pch=19,col='#176B78');axis(2,at=4:1,labels=c('Lectura: 1-3 veces','Lectura: 4-6 veces','Lectura: todos los dias','Al menos 10 libros infantiles'),las=1,cex.axis=.85);abline(v=0,lty=2,col='gray50');segments(rr$li,4:1,rr$ls,4:1,lwd=2,col='#176B78');mtext('Referencias: nunca en 7 dias; no observar 10 libros infantiles. M2 ponderado, n = 5016.',side=3,line=.2,cex=.75)}
svg('figuras/asociaciones.svg',width=11,height=5);forest();dev.off();png('figuras/asociaciones.png',width=3300,height=1500,res=300);forest();dev.off()
print(res)


