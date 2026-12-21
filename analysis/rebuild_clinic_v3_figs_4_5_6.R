# Rebuild only CLINIC V3 Figures 4, 5, and 6 with layout/CI fixes.

out_dir <- "manuscript/CLINIC_V3/figures"

palette <- list(
  ink="#242424", light_gray="#E4E4E4", orange="#E1762F",
  crimson="#AC3940", teal="#008C8C", cyan="#28B6D1",
  lime="#C5E354", yellow="#F2C81C", green="#72BA28", purple="#8D4C89",
  blue="#3283A6", slate="#3E5B85", rose="#E73F62"
)
ink <- palette$ink
white <- "#FFFFFF"

export_plot <- function(name, width, height, draw_fun) {
  png(file.path(out_dir,paste0(name,".png")),
      width=width,height=height,units="in",res=300,type="cairo",bg="white")
  par(oma=c(1,0.8,0.8,0.8))
  draw_fun()
  dev.off()
  pdf(file.path(out_dir,paste0(name,".pdf")),
      width=width,height=height,bg="white",useDingbats=FALSE)
  par(oma=c(1,0.8,0.8,0.8))
  draw_fun()
  dev.off()
}

definition <- data.frame(
  label=c("S2a 1 h","Primary 4 h","S2b 8 h","S2c midpoint","S6 reliable","One-day grace"),
  est=c(15.38,13.05,8.06,14.54,10.59,2.01),
  lo=c(12.27,8.41,1.71,11.11,6.50,0.64),
  hi=c(18.49,16.46,14.41,17.97,14.69,3.32),
  fill=c(palette$teal,palette$crimson,palette$slate,palette$blue,
         palette$purple,palette$green)
)
draw_definition <- function() {
  layout(matrix(c(1,2,3,3),nrow=2,byrow=TRUE),
         widths=c(1,1),heights=c(1,0.22))
  par(oma=c(0.8,0.5,0.8,0.6),family="sans",col.axis=ink)
  par(mar=c(4.3,7.9,3.2,0.8))
  y <- rev(seq_len(nrow(definition)))
  plot(NA,xlim=c(0,20),ylim=c(0.5,6.5),yaxt="n",bty="l",
       xlab="Difference in DAOOH90 (days)",ylab="",
       main="A  Definition and policy lollipops")
  axis(2,at=y,labels=definition$label,tick=FALSE,las=1)
  segments(definition$lo,y,definition$hi,y,col=definition$fill,lwd=3)
  points(definition$est,y,pch=21,bg=definition$fill,col=white,cex=1.5)
  abline(v=0,lty=2,col=ink)
  par(mar=c(4.3,4.5,3.2,1.2))
  support <- data.frame(
    label=c("Strict","Sedation","Sedation+doc","Care adj.","Grace","Selection"),
    ess=c(157.8,140.5,139.3,157.8,1044.8,68.0),
    est=c(13.05,13.18,13.02,7.38,2.01,13.57),
    fill=c(palette$crimson,palette$green,palette$teal,palette$yellow,
           palette$rose,palette$cyan)
  )
  bubble_border <- c(white,white,white,ink,white,ink)
  plot(NA,xlim=c(50,1400),ylim=c(0,19),log="x",bty="l",
       xlab="Effective Strategy-A sample size (log scale)",ylab="Difference (days)",
       main="B  Support-versus-estimate bubbles")
  points(support$ess,support$est,pch=21,bg=support$fill,col=bubble_border,
         cex=sqrt(support$ess)/12,lwd=1.2)
  label_x <- c(62,140,140,220,650,78)
  label_y <- c(14.2,16.0,10.2,7.5,2.8,11.4)
  text(label_x,label_y,labels=support$label,col=ink,cex=0.72)
  segments(label_x,label_y,support$ess,support$est,col=ink,lwd=0.8)
  abline(h=0,lty=2,col=ink)
  par(mar=c(0.1,1.0,0.1,1.0))
  plot.new(); plot.window(xlim=c(0,1),ylim=c(0,1))
  text(0.5,0.86,"Bubble size: effective Strategy-A n",col=ink,cex=0.78)
  legend_x <- c(0.38,0.50,0.62)
  legend_n <- c(68,158,1045)
  points(legend_x,rep(0.42,3),pch=21,
         bg=palette$blue,col=white,cex=sqrt(legend_n)/12)
  text(legend_x,rep(0.07,3),labels=as.character(legend_n),col=ink,cex=0.75)
  layout(1)
}
export_plot("figure4_lollipop_and_bubbles",11.5,5.8,draw_definition)

rob <- data.frame(
  label=c("Primary","+ prior-day sedation","+ sedation/documentation",
          "Care-documentation adjusted","One-day grace","Selection standardized",
          "Earlier calendar eras","Later calendar eras"),
  est=c(13.05,13.18,13.02,7.38,2.01,13.57,10.66,12.94),
  lo=c(8.41,9.35,9.14,3.65,0.64,8.96,3.45,8.93),
  hi=c(16.46,17.02,16.90,11.12,3.32,18.19,17.87,16.95),
  fill=c(palette$crimson,palette$green,palette$teal,palette$orange,
         palette$purple,palette$rose,palette$slate,palette$blue)
)
draw_robust <- function() {
  par(family="sans",col.axis=ink,mar=c(4.0,13.0,2.8,4.5))
  y <- rev(seq_len(nrow(rob)))
  plot(NA,xlim=c(0,30),ylim=c(0.5,nrow(rob)+0.5),yaxt="n",bty="l",
       xlab="Difference in acute-system-free days",ylab="",
       main="Robustness dumbbell plot")
  axis(2,at=y,labels=rob$label,tick=FALSE,las=1)
  segments(rob$lo,y,rob$hi,y,col=rob$fill,lwd=3)
  points(rob$est,y,pch=21,bg=rob$fill,col=white,cex=1.5)
  text(rob$hi+0.4,y,labels=sprintf("%.2f (%.2f–%.2f)",rob$est,rob$lo,rob$hi),
       cex=0.75,col=ink)
  abline(v=13.05,lty=2,col=ink)
}
export_plot("figure5_robustness_dumbbell",9.5,5.3,draw_robust)

draw_diagnostics <- function() {
  layout(matrix(c(1,2),nrow=1),widths=c(1,1))
  par(family="sans",col.axis=ink)
  par(mar=c(4.3,5,3,1))
  vals <- c(-3.05,1.32)
  lows <- c(-4.02,-2.44)
  highs <- c(-2.07,5.08)
  cols <- c(palette$crimson,palette$teal)
  bp <- barplot(vals,names.arg=c("Missed turning","Missed oral care"),
                col=cols,border=NA,horiz=TRUE,xlim=c(-6,7),
                xlab="Difference in days",main="A  Diverging negative controls")
  abline(v=0,lwd=1.2,col=ink)
  segments(lows,bp,highs,bp,col=ink,lwd=1.5)
  segments(lows,bp-0.08,lows,bp+0.08,col=ink,lwd=1.5)
  segments(highs,bp-0.08,highs,bp+0.08,col=ink,lwd=1.5)
  text(vals+ifelse(vals>0,0.35,-0.35),bp,labels=sprintf("%.2f",vals),
       col=ink,cex=0.9)
  par(mar=c(4.3,4.5,3,1))
  x <- c(0,20,40,60); y <- c(3.00,2.25,1.86,1.58)
  plot(x,y,type="n",xlim=c(0,60),ylim=c(0,3.5),bty="l",
       xlab="Unrecorded missed opportunities (%)",ylab="Observed coefficient (days)",
       main="B  Dilution area")
  polygon(c(0,20,40,60,60,0),c(3,2.25,1.86,1.58,0,0),
          col=adjustcolor(palette$light_gray,alpha.f=0.8),border=NA)
  lines(x,y,col=palette$orange,lwd=3)
  points(x,y,pch=21,bg=palette$orange,col=white,cex=1.4)
  text(x,y+0.22,labels=sprintf("%.2f",y),col=ink,cex=0.85)
  abline(h=3,lty=2,col=ink)
  layout(1)
}
export_plot("figure6_negative_controls_and_dilution",11.5,5.0,draw_diagnostics)

message("Rebuilt Figures 4, 5, and 6 only.")
