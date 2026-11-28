args<-commandArgs(FALSE);s<-sub('^--file=','',args[grepl('^--file=',args)]);if(length(s))setwd(dirname(dirname(normalizePath(s))))
flow<-read.csv('tablas/flujo.csv');stopifnot(identical(as.integer(flow$n),c(11692L,9561L,9423L,8858L,6295L,5016L)))
draw<-function(){
 par(mar=c(0,0,0,0));plot.new();plot.window(xlim=c(0,1),ylim=c(0,1))
 text(.5,.96,'Participant flow for the primary analysis',cex=1.2,font=2)
 ys<-seq(.86,.16,length.out=6)
 labels<-c('Original cohort assessed in 2012\nn = 11,692','Aged 36-71 months in 2012\nn = 9,561','Valid reading and both HOME2 items\nn = 9,423','Complete baseline analysis variables\nn = 8,858','Observed vocabulary outcome in 2024\nn = 6,295','Primary four-wave weighted domain\nn = 5,016')
 excluded<-c('Outside age criterion\nn = 2,131','At least one exposure or\nadult-book item missing\nn = 138','Other baseline variables\nmissing or excluded\nn = 565','2024 vocabulary\nnot observed\nn = 2,563','Four-wave panel weight\nnot available\nn = 1,279')
 for(k in 1:6){rect(.06,ys[k]-.042,.59,ys[k]+.042,border='#176B78',col=if(k==6)'#E4F0F2' else 'white',lwd=1.3);text(.325,ys[k],labels[k],cex=.9)
  if(k<6){mid<-(ys[k]+ys[k+1])/2;arrows(.325,ys[k]-.043,.325,ys[k+1]+.047,length=.07,lwd=1.1);arrows(.325,mid,.645,mid,length=.06,col='gray40');text(.67,mid,excluded[k],adj=0,cex=.78)}}
 text(.5,.055,'Counts are sequential. Primary complete-case domain; the categorical-imputation\nsensitivity uses a separate sample of 6,586 described in its supplement.',cex=.75)
}
svg('figuras/participant_flow.svg',width=9,height=10);draw();dev.off()
png('figuras/participant_flow.png',width=2700,height=3000,res=300);draw();dev.off()
