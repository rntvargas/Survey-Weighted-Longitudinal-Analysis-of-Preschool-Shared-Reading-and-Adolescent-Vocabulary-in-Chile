args<-commandArgs(FALSE);s<-sub('^--file=','',args[grepl('^--file=',args)]);if(length(s))setwd(dirname(dirname(normalizePath(s))))
.libPaths(c(normalizePath('../../work/Rlibrary'),.libPaths()));library(survey);library(splines);options(survey.lonely.psu='adjust')
fr<-read.csv('datos/panel4_ampliado.csv')
fr$analisis<-!is.na(fr$analisis)&tolower(as.character(fr$analisis))=='true'
for(v in c('sexo','region','area','educ_cuidador10','ingreso_grupo10','lectura')){fr[[v]][fr[[v]]=='']<-NA;fr[[v]]<-factor(fr[[v]])}
f2<-tvip_est24~lectura+libros+adultos+edad_meses12+I(edad_meses12^2)+sexo+region+area+educ_cuidador10+ingreso_grupo10+edad_cuidador10+tam_hogar10+tvip12+I(tvip12^2)
des<-svydesign(ids=~1,strata=~estrato,weights=~f_exp_10121724,data=fr)
dom<-subset(des,analisis);wa<-subset(des,analisis&!is.na(wais_vocab10));a<-subset(fr,analisis)
terms<-c('lectura2','lectura3','lectura4','libros');rows<-list()
rob<-function(m){X<-model.matrix(m);B<-solve(crossprod(X));z<-residuals(m)/(1-hatvalues(m));B%*%crossprod(X,X*as.numeric(z^2))%*%B}
record<-function(m,name,sv=TRUE){V<-if(sv)vcov(m) else rob(m);df<-m$df.residual;se<-sqrt(diag(V));ci<-if(sv)confint(m) else cbind(coef(m)-qt(.975,df)*se,coef(m)+qt(.975,df)*se);for(t in terms)rows[[length(rows)+1]]<<-data.frame(modelo=name,termino=t,n=nobs(m),b=coef(m)[t],se=se[t],li=ci[t,1],ls=ci[t,2],p=2*pt(-abs(coef(m)[t]/se[t]),df))}
m0<-svyglm(f2,wa);mw<-svyglm(update(f2,.~.+wais_vocab10+I(wais_vocab10^2)),wa)
record(m0,'M2 submuestra WAIS');record(mw,'M2 mas WAIS 2010')
record(lm(f2,a),'M2 sin ponderar mismo dominio',FALSE)
# Construir bases sobre los casos del dominio, nunca sobre otros participantes.
for(v in c('edad_meses12','tvip12')){
 z<-ns(a[[v]],df=3);zz<-predict(z,fr[[v]])
 for(j in 1:3)fr[[paste0(v,'_s',j)]]<-zz[,j]
}
des_s<-svydesign(ids=~1,strata=~estrato,weights=~f_exp_10121724,data=fr)
fs<-tvip_est24~lectura+libros+adultos+edad_meses12_s1+edad_meses12_s2+edad_meses12_s3+sexo+region+area+educ_cuidador10+ingreso_grupo10+edad_cuidador10+tam_hogar10+tvip12_s1+tvip12_s2+tvip12_s3
record(svyglm(fs,subset(des_s,analisis)),'M2 splines naturales')
out<-do.call(rbind,rows);rownames(out)<-NULL;write.csv(out,'tablas/sensibilidades_ampliadas.csv',row.names=FALSE)
write.csv(data.frame(n_principal=nrow(a),n_wais=nobs(mw),faltantes_wais=sum(is.na(a$wais_vocab10)),media_wais=mean(a$wais_vocab10,na.rm=TRUE),min_wais=min(a$wais_vocab10,na.rm=TRUE),max_wais=max(a$wais_vocab10,na.rm=TRUE)),'tablas/disponibilidad_wais.csv',row.names=FALSE)
desc<-list()
for(v in c('tvip_est24','tvip12','edad_meses12','edad_cuidador10','tam_hogar10','libros','adultos','lectura','sexo','region','area','educ_cuidador10','ingreso_grupo10')){
 z<-svymean(as.formula(paste0('~',v)),dom);vv<-as.numeric(SE(z));b<-as.numeric(coef(z));
 desc[[v]]<-data.frame(variable=names(coef(z)),estimacion=b,se=vv,li=b-qt(.975,degf(dom))*vv,ls=b+qt(.975,degf(dom))*vv,n=nrow(a))
}
write.csv(do.call(rbind,desc),'tablas/descriptivos_completos.csv',row.names=FALSE)
bo<-read.csv('tablas/bootstrap_coeficientes.csv',check.names=FALSE);stopifnot(nrow(bo)==1000,all(complete.cases(bo)))
pr<-do.call(rbind,lapply(c(300,500,1000),function(n)do.call(rbind,lapply(terms,function(t){q<-quantile(bo[1:n,t],c(.025,.975));data.frame(replicas=n,termino=t,li=q[1],ls=q[2])}))))
write.csv(pr,'tablas/precision_bootstrap.csv',row.names=FALSE)
capture.output(sessionInfo(),file='tablas/sessionInfo_ampliacion.txt');print(out)
