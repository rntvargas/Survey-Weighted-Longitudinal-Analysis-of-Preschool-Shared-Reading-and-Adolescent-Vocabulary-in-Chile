args<-commandArgs(FALSE);s<-sub('^--file=','',args[grepl('^--file=',args)]);if(length(s))setwd(dirname(dirname(normalizePath(s))))
d<-read.csv('datos/base.csv');fr<-read.csv('datos/panel4.csv')
for(v in c('elegible','basal_completo','analisis')){d[[v]]<-tolower(as.character(d[[v]]))=='true';fr[[v]]<-!is.na(fr[[v]])&tolower(as.character(fr[[v]]))=='true'}
for(v in c('sexo','region','area','educ_cuidador10','ingreso_grupo10','lectura'))d[[v]]<-factor(d[[v]])
pool<-subset(d,basal_completo);o<-pool$observado==1
f<-observado~lectura+libros+adultos+edad_meses12+I(edad_meses12^2)+sexo+region+area+educ_cuidador10+ingreso_grupo10+edad_cuidador10+tam_hogar10+tvip12+I(tvip12^2)
g<-glm(f,pool,family=binomial());pr<-predict(g,type='response');w<-mean(o)/pr[o];cuts<-quantile(w,c(.01,.99));w<-pmax(cuts[1],pmin(cuts[2],w))
X<-model.matrix(f,pool);X<-X[,colnames(X)!='(Intercept)',drop=FALSE];sdref<-apply(X,2,sd)
bal<-data.frame(variable=colnames(X),media_basal=colMeans(X),media_observados=colMeans(X[o,]),media_ipw=apply(X[o,,drop=FALSE],2,weighted.mean,w=w),de_referencia=sdref)
bal$smd_sin<-(bal$media_observados-bal$media_basal)/sdref;bal$smd_ipw<-(bal$media_ipw-bal$media_basal)/sdref;write.csv(bal,'tablas/balance_seguimiento.csv',row.names=FALSE)
el<-subset(d,elegible);vars<-c('edad_meses12','edad_cuidador10','tam_hogar10')
rows<-lapply(vars,function(v){x<-el[[v]];cc<-el$basal_completo;data.frame(variable=v,n_completos=sum(cc),n_incompletos=sum(!cc),media_completos=mean(x[cc]),media_incompletos=mean(x[!cc]),smd=(mean(x[cc])-mean(x[!cc]))/sd(x))})
write.csv(do.call(rbind,rows),'tablas/faltantes_basales_comparacion.csv',row.names=FALSE)
ww<-fr$f_exp_10121724[fr$analisis];write.csv(data.frame(n=length(ww),min=min(ww),p50=median(ww),p99=quantile(ww,.99),max=max(ww),ESS_kish=sum(ww)^2/sum(ww^2),max_abs_smd_sin=max(abs(bal$smd_sin)),max_abs_smd_ipw=max(abs(bal$smd_ipw))),'tablas/diagnostico_pesos.csv',row.names=FALSE)
# Balance respecto del conjunto basal, no balance entre categorias de exposicion.
plotbal<-function(){ix<-order(abs(bal$smd_sin),decreasing=TRUE)[1:12];b<-bal[ix,];par(mar=c(5,12,3,2));plot(b$smd_sin,12:1,xlim=range(c(b$smd_sin,b$smd_ipw,0))*1.2,ylim=c(.5,12.5),pch=1,col='#777777',yaxt='n',ylab='',xlab='Diferencia estandarizada respecto al conjunto basal',main='Balance de seleccion por seguimiento');axis(2,at=12:1,labels=b$variable,las=1,cex.axis=.7);points(b$smd_ipw,12:1,pch=19,col='#176B78');abline(v=0,lty=2,col='gray60');legend('bottomright',c('Antes','Despues de IPW'),pch=c(1,19),col=c('#777777','#176B78'),bty='n',cex=.8)}
svg('figuras/balance_seguimiento.svg',width=9,height=6);plotbal();dev.off();png('figuras/balance_seguimiento.png',width=2700,height=1800,res=300);plotbal();dev.off()
print(read.csv('tablas/diagnostico_pesos.csv'));print(do.call(rbind,rows))
