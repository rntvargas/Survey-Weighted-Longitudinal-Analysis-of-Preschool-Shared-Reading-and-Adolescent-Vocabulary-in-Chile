args<-commandArgs(FALSE);s<-sub('^--file=','',args[grepl('^--file=',args)]);if(length(s))setwd(dirname(dirname(normalizePath(s))))
.libPaths(c(normalizePath('../../work/Rlibrary'),.libPaths()));library(smcfcs);library(mitools)
d<-read.csv('datos/imputacion_categorica.csv',na.strings=c('','NA'))
f<-tvip_est24~lectura+libros+adultos+edad_meses12+I(edad_meses12^2)+sexo+region+area+educ_cuidador10+ingreso_grupo10+edad_cuidador10+tam_hogar10+tvip12+I(tvip12^2)
d<-d[,all.vars(f)]
for(v in c('lectura','sexo','region','area','educ_cuidador10','ingreso_grupo10'))d[[v]]<-factor(d[[v]])
stopifnot(nrow(d)==6586,sum(complete.cases(d))==6295)
method<-rep('',ncol(d));method[match(c('educ_cuidador10','ingreso_grupo10'),names(d))]<-'mlogit'
warnings_found<-character();RNGkind("L'Ecuyer-CMRG");set.seed(20260926)
seeds<-vector('list',30);seeds[[1]]<-.Random.seed
for(k in 2:30)seeds[[k]]<-parallel::nextRNGStream(seeds[[k-1]])
saveRDS(seeds,'datos/imputacion_semillas.rds')
libpaths<-.libPaths();formula_text<-paste(deparse(f),collapse=' ')
cl<-parallel::makeCluster(4)
parallel::clusterExport(cl,c('libpaths','d','formula_text','method','seeds'))
parallel::clusterEvalQ(cl,{.libPaths(libpaths);library(smcfcs);NULL})
chains<-tryCatch(parallel::parLapply(cl,seq_len(30),function(k){
  assign('.Random.seed',seeds[[k]],envir=.GlobalEnv);ww<-character()
  out<-withCallingHandlers(smcfcs(d,smtype='lm',smformula=formula_text,method=method,m=1,numit=30,rjlimit=10000),warning=function(w){ww<<-c(ww,conditionMessage(w));invokeRestart('muffleWarning')})
  list(imp=out,warnings=ww)
}),finally=parallel::stopCluster(cl))
imp<-list(impDatasets=lapply(chains,function(x)x$imp$impDatasets[[1]]))
dim1<-dim(chains[[1]]$imp$smCoefIter);imp$smCoefIter<-array(NA_real_,c(30,dim1[2],dim1[3]))
for(k in seq_len(30))imp$smCoefIter[k,,]<-chains[[k]]$imp$smCoefIter[1,,]
warnings_found<-unlist(lapply(chains,function(x)x$warnings))
saveRDS(imp,'datos/imputaciones_categoricas.rds')
writeLines(if(length(warnings_found))unique(warnings_found) else 'No imputation warnings.','tablas/imputacion_advertencias.txt')
stopifnot(all(vapply(imp$impDatasets,function(x)all(complete.cases(x)),logical(1))))
# Verify observed entries, including outcomes, are not changed.
for(x in imp$impDatasets)for(v in names(d))stopifnot(all(as.character(x[[v]][!is.na(d[[v]])])==as.character(d[[v]][!is.na(d[[v]])])))
hc3<-function(m){X<-model.matrix(m);B<-solve(crossprod(X));z<-residuals(m)/(1-hatvalues(m));B%*%crossprod(X,X*as.numeric(z^2))%*%B}
models<-lapply(imp$impDatasets,function(x)lm(f,data=x));est<-lapply(models,coef);vars<-lapply(models,hc3)
combined<-MIcombine(est,vars,df.complete=df.residual(models[[1]]))
se<-sqrt(diag(combined$variance));b<-combined$coefficients;df<-combined$df
result<-data.frame(modelo='M2 imputacion categorica HC3',termino=names(b),n=nrow(d),b=b,se=se,li=b-qt(.975,df)*se,ls=b+qt(.975,df)*se,p=2*pt(-abs(b/se),df),df=df,fraccion_informacion_faltante=combined$missinfo)
coefs<-do.call(rbind,est);result$mcse_coef<-apply(coefs,2,sd)/sqrt(nrow(coefs));result$mcse_rel_se<-result$mcse_coef/result$se
terms<-c('lectura2','lectura3','lectura4','libros')
write.csv(result,'tablas/imputacion_coeficientes_completos.csv',row.names=FALSE)
write.csv(result[result$termino%in%terms,],'tablas/imputacion_resultados.csv',row.names=FALSE)
write.csv(coefs,'tablas/imputacion_estimaciones_por_base.csv',row.names=FALSE)
traces<-do.call(rbind,lapply(seq_len(dim(imp$smCoefIter)[1]),function(k){a<-as.data.frame(t(imp$smCoefIter[k,,]));names(a)<-names(b);a$imputacion<-k;a$iteracion<-seq_len(nrow(a));a}))
write.csv(traces,'tablas/imputacion_trazas.csv',row.names=FALSE)
dist<-list();for(v in c('educ_cuidador10','ingreso_grupo10'))for(k in seq_along(imp$impDatasets)){tab<-table(imp$impDatasets[[k]][is.na(d[[v]]),v]);dist[[length(dist)+1]]<-data.frame(variable=v,imputacion=k,categoria=names(tab),n=as.numeric(tab))}
write.csv(do.call(rbind,dist),'tablas/imputacion_distribuciones.csv',row.names=FALSE)
png('figuras/imputation_traces.png',width=2700,height=1800,res=240);par(mfrow=c(2,2),mar=c(4,4,3,1))
for(v in terms){ix<-match(v,names(b));matplot(t(imp$smCoefIter[,ix,]),type='l',lty=1,col=adjustcolor('#176B78',alpha.f=.25),xlab='Iteration',ylab='Coefficient',main=v);abline(h=b[v],lty=2)}
dev.off();capture.output(sessionInfo(),file='tablas/sessionInfo_imputacion.txt');print(result[result$termino%in%terms,]);print(unique(warnings_found))
