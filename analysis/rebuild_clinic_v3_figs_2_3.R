# Rebuild only CLINIC V3 Figures 2 and 3 with unambiguous uppercase axis labels.

out_dir <- "manuscript/CLINIC_V3/figures"
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)

palette <- list(
  ink = "#242424", light_gray = "#E4E4E4", blue = "#3283A6",
  cyan = "#28B6D1", lime = "#C5E354", orange = "#E1762F",
  yellow = "#F8E288", green = "#72BA28", purple = "#8D4C89"
)
ink <- palette$ink
white <- "#FFFFFF"

export_plot <- function(name, width, height, draw_fun) {
  png(file.path(out_dir, paste0(name, ".png")),
      width=width, height=height, units="in", res=300, type="cairo", bg="white")
  par(oma=c(1,0.8,0.8,0.8))
  draw_fun()
  dev.off()
  pdf(file.path(out_dir, paste0(name, ".pdf")),
      width=width, height=height, bg="white", useDingbats=FALSE)
  par(oma=c(1,0.8,0.8,0.8))
  draw_fun()
  dev.off()
}

daily <- data.frame(
  day=1:7,
  S0=c(1294,1470,1937,2124,1839,1592,1353),
  S1=c(1315,1045,717,135,53,23,19),
  S2=c(0,3,0,0,0,0,0),
  S3=c(97,188,52,14,1,5,0)
)
daily_prop <- sweep(as.matrix(daily[,2:5]), 1, rowSums(daily[,2:5]), "/") * 100

draw_cohort <- function() {
  layout(matrix(c(1,2), nrow=1), widths=c(1.05,1))
  par(oma=c(1.4,0.5,1.8,0.5), family="sans", col.axis=ink)
  par(mar=c(3.5,2.0,3.2,1.0))
  plot.new(); plot.window(xlim=c(0,1), ylim=c(0,1))
  stages <- c("Administrative\n31,119","After exclusions\n27,975",
              "TEAM-eligible\n5,363","Record-complete\n2,706")
  widths <- c(0.92,0.78,0.58,0.43)
  ys <- c(0.78,0.56,0.34,0.12)
  fills <- c(palette$blue,palette$cyan,palette$lime,palette$orange)
  for (i in 1:4) {
    x0 <- (1-widths[i])/2; x1 <- 1-x0
    polygon(c(x0,x1,x1-0.035,x0+0.035),
            c(ys[i]+0.14,ys[i]+0.14,ys[i],ys[i]),
            col=fills[i],border=ink,lwd=1.2)
    text(0.5,ys[i]+0.07,stages[i],col=ink,cex=0.9)
  }
  title("A  Cohort funnel",adj=0,col.main=ink)
  par(mar=c(3.8,4.2,3.2,1.0))
  plot(NA,xlim=c(1,7),ylim=c(0,100),xlab="ICU DAY",ylab="Composition (%)",
       xaxt="n",bty="l",main="B  Four-state area trajectory")
  axis(1,at=1:7)
  cum <- rep(0,7)
  fills <- c(palette$light_gray,palette$orange,palette$yellow,palette$green)
  for (j in 1:4) {
    lower <- cum; cum <- cum + daily_prop[,j]
    polygon(c(1:7,7:1),c(cum,rev(lower)),
            col=adjustcolor(fills[j],alpha.f=0.88),border="white",lwd=1.2)
  }
  legend("bottomleft",
         legend=c("S0 ineligible","S1 bed-level","S2 no record","S3 out-of-bed"),
         fill=fills,border=NA,bty="n",cex=0.78,text.col=ink)
  mtext("Cohort assembly and opportunity composition",outer=TRUE,col=ink,font=2)
  layout(1)
}
export_plot("figure2_funnel_and_area",11.5,5.6,draw_cohort)

draw_opportunity <- function() {
  layout(matrix(c(1,2),nrow=1),widths=c(1.15,1))
  par(family="sans",col.axis=ink)
  par(mar=c(4.5,4.2,3.2,1.0))
  heat_cols <- colorRampPalette(c("#F7F7F7",palette$yellow,palette$orange,
                                  palette$cyan,palette$purple))(100)
  image(x=1:4,y=1:7,z=t(daily_prop),col=heat_cols,axes=FALSE,
        xlab="Activity state",ylab="ICU DAY",
        main="A  Daily activity-state heatmap")
  axis(1,at=1:4,labels=c("S0","S1","S2","S3"),col=ink,col.axis=ink)
  axis(2,at=1:7,labels=1:7,col=ink,col.axis=ink)
  vals <- round(t(daily_prop),1)
  for (xi in 1:4) for (yi in 1:7)
    text(xi,yi,labels=vals[xi,yi],col=ifelse(vals[xi,yi]>55,white,ink),cex=0.72)
  par(mar=c(3.8,4.2,3.2,1.0))
  mro_counts <- c(266,1689,606,145)
  bp2 <- barplot(mro_counts,names.arg=c("0","1","2","3+"),
                 col=c(palette$light_gray,palette$blue,palette$green,palette$orange),
                 border=NA,ylab="Stays",xlab="MISSED-OPPORTUNITY DAYS",
                 main="B  MRO-day distribution",ylim=c(0,2000))
  text(bp2,mro_counts+70,labels=format(mro_counts,big.mark=","),col=ink,cex=0.85)
  layout(1)
}
export_plot("figure3_heatmap_and_mro_distribution",11.5,5.0,draw_opportunity)

message("Rebuilt Figures 2 and 3 only.")
