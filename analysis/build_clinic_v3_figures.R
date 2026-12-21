# CLINIC V3 figures rendered entirely with base R.
# Palette extracted from 配色方案.docx (image-only source).

out_dir <- "manuscript/CLINIC_V3/figures"
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)

palette <- list(
  ink = "#242424",
  charcoal = "#3B3B3D",
  orange = "#E1762F",
  crimson = "#AC3940",
  dark_red = "#7A0000",
  pale_yellow = "#FBE184",
  yellow = "#F2C81C",
  teal = "#008C8C",
  cyan = "#28B6D1",
  lime = "#C5E354",
  green = "#72BA28",
  sage = "#A7BB81",
  purple = "#8D4C89",
  violet = "#543F7A",
  blue = "#3283A6",
  slate = "#3E5B85",
  rose = "#E73F62",
  pink = "#E29099",
  light_gray = "#E4E4E4"
)

ink <- palette$ink
white <- "#FFFFFF"
export_plot <- function(name, width, height, draw_fun) {
  png(
    file.path(out_dir, paste0(name, ".png")),
    width = width, height = height, units = "in", res = 300,
    type = "cairo", bg = "white"
  )
  par(oma = c(1, 0.8, 0.8, 0.8))
  draw_fun()
  dev.off()
  pdf(
    file.path(out_dir, paste0(name, ".pdf")),
    width = width, height = height, bg = "white", useDingbats = FALSE
  )
  par(oma = c(1, 0.8, 0.8, 0.8))
  draw_fun()
  dev.off()
}

base_par <- function() {
  par(
    mar = c(3.8, 4.2, 2.4, 1.0),
    family = "sans",
    col.axis = ink, col.lab = ink, col.main = ink, col = ink,
    fg = ink, las = 1, cex.axis = 0.85, cex.lab = 0.95
  )
}

# Figure 1: technical roadmap
draw_roadmap <- function() {
  par(mar = c(1, 1, 1, 1), family = "sans", col.axis = ink)
  plot.new()
  plot.window(xlim = c(0, 1), ylim = c(0, 1))
  box_set <- function(x, y, w, h, txt, fill) {
    rect(x, y, x + w, y + h, col = fill, border = ink, lwd = 1.4)
    text(x + w / 2, y + h / 2, txt, col = ink, cex = 0.92)
  }
  arrow_set <- function(x0, y0, x1, y1) {
    arrows(x0, y0, x1, y1, length = 0.08, lwd = 1.4, col = ink)
  }
  box_set(0.03, 0.73, 0.27, 0.16, "MIMIC-IV v3.1\n5,363 TEAM-eligible stays", palette$blue)
  box_set(0.365, 0.73, 0.27, 0.16, "Four-state daily audit\nS0–S3; S2 kept separate", palette$sage)
  box_set(0.70, 0.73, 0.27, 0.16, "Record-complete cohort\n2,706 stays", palette$orange)
  box_set(0.03, 0.38, 0.27, 0.17, "Exposure definitions\n1/4/8 h and S6", "#DCEAF4")
  box_set(0.365, 0.38, 0.27, 0.17, "Outcomes\nacute-system, index-only, envelope", palette$pale_yellow)
  box_set(0.70, 0.38, 0.27, 0.17, "Primary emulation\nCCW, two-part, sequential", palette$pink)
  box_set(0.03, 0.05, 0.27, 0.17, "Record completeness\nweights toward 5,363", palette$purple)
  box_set(0.365, 0.05, 0.27, 0.17, "Strategy intensity\nstrict versus grace", palette$lime)
  box_set(0.70, 0.05, 0.27, 0.17, "Care process\ntime-varying diagnostics", palette$teal)
  arrow_set(0.30, 0.81, 0.365, 0.81)
  arrow_set(0.635, 0.81, 0.70, 0.81)
  arrow_set(0.165, 0.73, 0.165, 0.55)
  arrow_set(0.50, 0.73, 0.50, 0.55)
  arrow_set(0.835, 0.73, 0.835, 0.55)
  arrow_set(0.165, 0.38, 0.165, 0.22)
  arrow_set(0.50, 0.38, 0.50, 0.22)
  arrow_set(0.835, 0.38, 0.835, 0.22)
  arrow_set(0.30, 0.465, 0.365, 0.465)
  arrow_set(0.635, 0.465, 0.70, 0.465)
  arrow_set(0.30, 0.135, 0.365, 0.135)
  arrow_set(0.635, 0.135, 0.70, 0.135)
  title("Technical roadmap for exposure measurement and policy comparison", col.main = ink, cex.main = 1.15)
}
export_plot("figure1_technical_roadmap", 11, 6.8, draw_roadmap)

# Figure 2A: funnel, 2B: area chart of daily activity-state composition
daily <- data.frame(
  day = 1:7,
  S0 = c(1294,1470,1937,2124,1839,1592,1353),
  S1 = c(1315,1045,717,135,53,23,19),
  S2 = c(0,3,0,0,0,0,0),
  S3 = c(97,188,52,14,1,5,0)
)
daily_prop <- sweep(as.matrix(daily[,2:5]), 1, rowSums(daily[,2:5]), "/") * 100
draw_cohort <- function() {
  layout(matrix(c(1,2), nrow = 1), widths = c(1.05, 1))
  par(oma = c(1.4,0.5,1.8,0.5), family = "sans", col.axis = ink)
  par(mar = c(3.5, 2.0, 3.2, 1.0))
  plot.new(); plot.window(xlim=c(0,1), ylim=c(0,1))
  stages <- c("Administrative\n31,119", "After exclusions\n27,975", "TEAM-eligible\n5,363", "Record-complete\n2,706")
  widths <- c(0.92,0.78,0.58,0.43)
  ys <- c(0.78,0.56,0.34,0.12)
  fills <- c(palette$blue,palette$cyan,palette$lime,palette$orange)
  for (i in 1:4) {
    x0 <- (1 - widths[i]) / 2; x1 <- 1 - x0
    polygon(c(x0,x1,x1-0.035,x0+0.035), c(ys[i]+0.14,ys[i]+0.14,ys[i],ys[i]),
            col=fills[i], border=ink, lwd=1.2)
    text(0.5, ys[i]+0.07, stages[i], col=ink, cex=0.9)
  }
  title("A  Cohort funnel", adj=0, col.main=ink)
  par(mar = c(3.8, 4.2, 3.2, 1.0))
  plot(NA, xlim=c(1,7), ylim=c(0,100), xlab="ICU DAY", ylab="Composition (%)",
       xaxt="n", bty="l", main="B  Four-state area trajectory")
  axis(1, at=1:7)
  cum <- rep(0, 7)
  fills <- c(palette$light_gray,palette$orange,palette$yellow,palette$green)
  for (j in 1:4) {
    lower <- cum
    cum <- cum + daily_prop[,j]
    polygon(c(1:7,7:1), c(cum, rev(lower)), col=adjustcolor(fills[j], alpha.f=0.88),
            border="white", lwd=1.2)
  }
  legend("bottomleft", legend=c("S0 ineligible","S1 bed-level","S2 no record","S3 out-of-bed"),
         fill=fills, border=NA, bty="n", cex=0.78, text.col=ink)
  mtext("Cohort assembly and opportunity composition", outer=TRUE, col=ink, font=2)
  layout(1)
}
export_plot("figure2_funnel_and_area", 11.5, 5.6, draw_cohort)

# Figure 3A: heatmap of daily states, 3B: MRO distribution
draw_opportunity <- function() {
  layout(matrix(c(1,2), nrow=1), widths=c(1.15,1))
  par(family="sans", col.axis=ink)
  par(mar=c(4.5,4.2,3.2,1.0))
  heat_cols <- colorRampPalette(c("#F7F7F7", palette$yellow, palette$orange,
                                  palette$teal, palette$violet))(100)
  image(
    x = 1:4, y = 1:7, z = t(daily_prop), col = heat_cols,
    axes = FALSE, xlab = "Activity state", ylab = "ICU DAY",
    main = "A  Daily activity-state heatmap"
  )
  axis(1, at = 1:4, labels = c("S0","S1","S2","S3"), col=ink, col.axis=ink)
  axis(2, at = 1:7, labels = 1:7, col=ink, col.axis=ink)
  vals <- round(t(daily_prop), 1)
  for (xi in 1:4) for (yi in 1:7) {
    text(xi, yi, labels=vals[xi, yi], col=ifelse(vals[xi,yi]>55,white,ink), cex=0.72)
  }
  par(mar=c(3.8,4.2,3.2,1.0))
  mro_counts <- c(266,1689,606,145)
  mro_labels <- c("0","1","2","3+")
  bp2 <- barplot(mro_counts, names.arg=mro_labels, col=c(palette$light_gray,
                palette$blue,palette$green,palette$orange), border=NA,
                ylab="Stays", xlab="MISSED-OPPORTUNITY DAYS",
                main="B  MRO-day distribution", ylim=c(0,2000))
  text(bp2, mro_counts+70, labels=format(mro_counts,big.mark=","), col=ink, cex=0.85)
  layout(1)
}
export_plot("figure3_heatmap_and_mro_distribution", 11.5, 5.0, draw_opportunity)

# Figure 4: exposure-definition lollipop and support bubble
definition <- data.frame(
  label=c("S2a 1 h","Primary 4 h","S2b 8 h","S2c midpoint","S6 reliable","One-day grace"),
  est=c(15.38,13.05,8.06,14.54,10.59,2.01),
  lo=c(12.27,8.41,1.71,11.11,6.50,0.64),
  hi=c(18.49,16.46,14.41,17.97,14.69,3.32),
  fill=c(palette$teal,palette$crimson,palette$slate,palette$blue,
         palette$purple,palette$green)
)
draw_definition <- function() {
  layout(matrix(c(1,2,3,3), nrow=2, byrow=TRUE),
         widths=c(1,1), heights=c(1,0.22))
  par(oma=c(0.8,0.5,0.8,0.6), family="sans", col.axis=ink)
  par(mar=c(4.3,7.9,3.2,0.8))
  y <- rev(seq_len(nrow(definition)))
  plot(NA, xlim=c(0,20), ylim=c(0.5,6.5), yaxt="n", bty="l",
       xlab="Difference in DAOOH90 (days)", ylab="",
       main="A  Definition and policy lollipops")
  axis(2, at=y, labels=definition$label, tick=FALSE, las=1)
  segments(definition$lo, y, definition$hi, y, col=definition$fill, lwd=3)
  points(definition$est, y, pch=21, bg=definition$fill, col=white, cex=1.5)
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
  plot(NA, xlim=c(50,1400), ylim=c(0,19), log="x", bty="l",
       xlab="Effective Strategy-A sample size (log scale)", ylab="Difference (days)",
       main="B  Support-versus-estimate bubbles")
  points(support$ess, support$est, pch=21, bg=support$fill, col=bubble_border,
         cex=sqrt(support$ess)/12, lwd=1.2)
  label_x <- c(62,140,140,220,650,78)
  label_y <- c(14.2,16.0,10.2,7.5,2.8,11.4)
  text(label_x, label_y, labels=support$label, col=ink, cex=0.72)
  segments(label_x, label_y, support$ess, support$est, col=ink, lwd=0.8)
  abline(h=0,lty=2,col=ink)
  par(mar=c(0.1,1.0,0.1,1.0))
  plot.new(); plot.window(xlim=c(0,1), ylim=c(0,1))
  text(0.5,0.86,"Bubble size: effective Strategy-A n",col=ink,cex=0.78)
  legend_x <- c(0.38,0.50,0.62)
  legend_n <- c(68,158,1045)
  points(legend_x,rep(0.42,3),pch=21,
         bg=palette$blue,col=white,cex=sqrt(legend_n)/12)
  text(legend_x,rep(0.07,3),labels=as.character(legend_n),col=ink,cex=0.75)
  layout(1)
}
export_plot("figure4_lollipop_and_bubbles", 11.5, 5.8, draw_definition)

# Figure 5: dumbbell of robustness estimates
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
  par(family="sans", col.axis=ink, mar=c(4.0,13.0,2.8,4.5))
  y <- rev(seq_len(nrow(rob)))
  plot(NA, xlim=c(0,30), ylim=c(0.5,nrow(rob)+0.5), yaxt="n", bty="l",
       xlab="Difference in acute-system-free days", ylab="",
       main="Robustness dumbbell plot")
  axis(2, at=y, labels=rob$label, tick=FALSE, las=1)
  segments(rob$lo,y,rob$hi,y,col=rob$fill,lwd=3)
  points(rob$est,y,pch=21,bg=rob$fill,col=white,cex=1.5)
  text(rob$hi+0.4,y,labels=sprintf("%.2f (%.2f–%.2f)",rob$est,rob$lo,rob$hi),
       cex=0.75,col=ink)
  abline(v=13.05,lty=2,col=ink)
}
export_plot("figure5_robustness_dumbbell", 9.5, 5.3, draw_robust)

# Figure 6A: diverging negative-control bars, 6B: dilution area
draw_diagnostics <- function() {
  layout(matrix(c(1,2), nrow=1), widths=c(1,1))
  par(family="sans", col.axis=ink)
  par(mar=c(4,5,3,1))
  vals <- c(-3.05,1.32)
  lows <- c(-4.02,-2.44)
  highs <- c(-2.07,5.08)
  cols <- c(palette$crimson,palette$teal)
  bp <- barplot(vals, names.arg=c("Missed turning","Missed oral care"),
                col=cols, border=NA, horiz=TRUE, xlim=c(-6,7),
                xlab="Difference in days", main="A  Diverging negative controls")
  abline(v=0,lwd=1.2,col=ink)
  segments(lows,bp,highs,bp,col=ink,lwd=1.5)
  segments(lows,bp-0.08,lows,bp+0.08,col=ink,lwd=1.5)
  segments(highs,bp-0.08,highs,bp+0.08,col=ink,lwd=1.5)
  text(vals+ifelse(vals>0,0.35,-0.35),bp,labels=sprintf("%.2f",vals),
       col=ink,cex=0.9)
  par(mar=c(4,4.5,3,1))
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
export_plot("figure6_negative_controls_and_dilution", 11.5, 5.0, draw_diagnostics)

message("CLINIC V3 R figures written to ", out_dir)
