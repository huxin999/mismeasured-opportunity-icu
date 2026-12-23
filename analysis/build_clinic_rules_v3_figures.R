# CLINIC rule-version V3 figures: six diverse R base graphics with a unified palette.

out_dir <- "manuscript/CLINIC_RULES_V3/figures"
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)

pal <- list(
  sand = "#D9CC97",
  cream = "#F8E288",
  gold = "#F2C81C",
  orange = "#E37632",
  maroon = "#780205",
  red = "#AA3844",
  rose = "#E73F62",
  pink = "#E29099",
  mauve = "#A76F98",
  purple = "#885287",
  violet = "#524079",
  cyan = "#28B6D1",
  blue = "#3283A6",
  slate = "#3E5B85",
  teal = "#0E8B88",
  lime = "#CAE462",
  green = "#72BA28",
  sage = "#A7BB81"
)
ink <- "#000000"
white <- "#FFFFFF"

export_plot <- function(name, width, height, draw_fun) {
  png(
    file.path(out_dir, paste0(name, ".png")),
    width = width, height = height, units = "in", res = 300,
    type = "cairo", bg = "white"
  )
  draw_fun()
  dev.off()
  pdf(
    file.path(out_dir, paste0(name, ".pdf")),
    width = width, height = height, bg = "white",
    useDingbats = FALSE
  )
  draw_fun()
  dev.off()
}

base_par <- function() {
  par(
    family = "sans", col.axis = ink, col.lab = ink, col.main = ink,
    fg = ink, las = 1, cex.axis = 0.85, cex.lab = 0.95
  )
}

# Figure 1: technical roadmap
draw_roadmap <- function() {
  par(mar = c(0.08, 0.08, 0.08, 0.08), family = "sans")
  plot.new()
  plot.window(xlim = c(0, 1), ylim = c(0, 1), xaxs = "i", yaxs = "i")

  rounded_rect <- function(x0, y0, x1, y1, rx = 0.016, ry = 0.028,
                           fill, border = ink, lwd = 1.5) {
    angles <- seq(0, pi / 2, length.out = 9)
    xs <- c(
      (x1 - rx) + rx * cos(angles),
      (x0 + rx) - rx * sin(angles),
      (x0 + rx) - rx * cos(angles),
      (x1 - rx) + rx * sin(angles)
    )
    ys <- c(
      (y1 - ry) + ry * sin(angles),
      (y1 - ry) + ry * cos(angles),
      (y0 + ry) - ry * sin(angles),
      (y0 + ry) - ry * cos(angles)
    )
    polygon(xs, ys, col = fill, border = border, lwd = lwd)
  }
  box_set <- function(x, y0, w, h, title, body, fill, text_col = ink,
                      title_cex = 1.06, body_cex = 0.80) {
    rounded_rect(x, y0, x + w, y0 + h, fill = fill)
    text(x + w / 2, y0 + h * 0.78, title, col = text_col,
         cex = title_cex, font = 2)
    text(x + w / 2, y0 + h * 0.38, body, col = text_col, cex = body_cex)
  }
  arrow_set <- function(x0, y0, x1, y1) {
    arrows(x0, y0, x1, y1, length = 0.075, lwd = 1.6, col = ink)
  }

  box_set(
    0.004, 0.790, 0.292, 0.206,
    "01  Data and cohort construction",
    paste0(
      "MIMIC-IV v3.1\n",
      "31,119 -> 27,975 -> 5,363 candidate stays\n",
      "2,706 record-complete stays"
    ),
    pal$blue, white
  )
  box_set(
    0.354, 0.790, 0.292, 0.206,
    "02  Candidate-day documentation",
    paste0(
      "3,699 candidate days\n",
      "S0-S3; S2 kept separate\n",
      "No clinician-confirmed session"
    ),
    pal$sage, ink
  )
  box_set(
    0.704, 0.790, 0.292, 0.206,
    "03  Full structured validation",
    paste0(
      "All 3,699 days\n",
      "Direct marker: 13.8% vs 82.5%\n",
      "MRO sensitivity: 90.2% -> 77.7%"
    ),
    pal$cream, ink
  )

  box_set(
    0.004, 0.438, 0.292, 0.206,
    "04  90-day outcomes",
    paste0(
      "Acute-system-free days\n",
      "Index-discharge-only outcome\n",
      "25.49-day nursing envelope"
    ),
    pal$pink, ink
  )
  box_set(
    0.354, 0.438, 0.292, 0.206,
    "05  Uncertainty propagation",
    paste0(
      "1,000 full two-stage bootstraps\n",
      "Refit adherence, weights and models\n",
      "Fixed-weight sensitivity retained"
    ),
    pal$lime, ink
  )
  box_set(
    0.704, 0.438, 0.292, 0.206,
    "06  Policy and sensitivity analyses",
    paste0(
      "Strict versus one-day grace\n",
      "Care-documentation diagnostics\n",
      "Origin-day adjustment"
    ),
    pal$orange, white
  )

  box_set(
    0.110, 0.003, 0.780, 0.246,
    "Calibrated interpretation",
    paste0(
      "Stable finding: large gap in documented out-of-bed activity\n",
      "Policy estimates: 2.01-13.05 days; sensitive to definition and support\n",
      "Documentation is not delivered care"
    ),
    pal$violet, white, title_cex = 1.10, body_cex = 0.76
  )

  arrow_set(0.296, 0.893, 0.354, 0.893)
  arrow_set(0.646, 0.893, 0.704, 0.893)
  arrow_set(0.150, 0.790, 0.150, 0.644)
  arrow_set(0.500, 0.790, 0.500, 0.644)
  arrow_set(0.850, 0.790, 0.850, 0.644)
  arrow_set(0.296, 0.541, 0.354, 0.541)
  arrow_set(0.646, 0.541, 0.704, 0.541)
  arrow_set(0.500, 0.438, 0.500, 0.249)
}
export_plot("figure1_technical_roadmap", 13.02, 5.93, draw_roadmap)

# Figure 2: cohort funnel and stacked opportunity-state area
daily <- data.frame(
  day = 1:7,
  S0 = c(1294, 1470, 1937, 2124, 1839, 1592, 1353),
  S1 = c(1315, 1045, 717, 135, 53, 23, 19),
  S2 = c(0, 3, 0, 0, 0, 0, 0),
  S3 = c(97, 188, 52, 14, 1, 5, 0)
)
daily_prop <- sweep(as.matrix(daily[, 2:5]), 1, rowSums(daily[, 2:5]), "/") * 100

draw_cohort <- function() {
  layout(matrix(c(1, 2), nrow = 1), widths = c(1.05, 1))
  par(oma = c(1.2, 0.5, 1.6, 0.5))
  base_par()

  par(mar = c(3.2, 2.0, 3.0, 1.0))
  plot.new()
  plot.window(xlim = c(0, 1), ylim = c(0, 1))
  stages <- c(
    "Administrative frame\n31,119",
    "After exclusions\n27,975",
    "TEAM-candidate\n5,363",
    "Record-complete\n2,706"
  )
  widths <- c(0.92, 0.78, 0.58, 0.43)
  ys <- c(0.78, 0.56, 0.34, 0.12)
  fills <- c(pal$blue, pal$cyan, pal$lime, pal$orange)
  text_cols <- c(white, ink, ink, white)
  for (i in 1:4) {
    x0 <- (1 - widths[i]) / 2
    x1 <- 1 - x0
    polygon(
      c(x0, x1, x1 - 0.035, x0 + 0.035),
      c(ys[i] + 0.14, ys[i] + 0.14, ys[i], ys[i]),
      col = fills[i], border = ink, lwd = 1.3
    )
    text(0.5, ys[i] + 0.07, stages[i], col = text_cols[i], cex = 0.88)
  }
  title("A  Cohort funnel", adj = 0, col.main = ink)

  par(mar = c(7.2, 4.2, 3.0, 1.0))
  base_par()
  plot(
    NA, xlim = c(1, 7), ylim = c(0, 100),
    xlab = "", ylab = "Composition (%)",
    xaxt = "n", bty = "l", main = "B  Four-state opportunity trajectory"
  )
  axis(1, at = 1:7)
  mtext("ICU DAY", side = 1, line = 2.5)
  cum <- rep(0, 7)
  area_fills <- c(pal$sand, pal$gold, pal$rose, pal$green)
  for (j in 1:4) {
    lower <- cum
    cum <- cum + daily_prop[, j]
    polygon(
      c(1:7, 7:1), c(cum, rev(lower)),
      col = area_fills[j], border = white, lwd = 1.2
    )
  }
  legend(
    "bottom",
    inset = c(0, -0.40),
    legend = c("S0 ineligible", "S1 bed-level", "S2 no record", "S3 out-of-bed"),
    fill = area_fills, border = NA, bty = "n", cex = 1.15,
    text.col = ink, ncol = 2, xpd = TRUE,
    x.intersp = 0.8, y.intersp = 0.95
  )
  mtext("Cohort assembly and daily candidate-state composition", outer = TRUE, col = ink, font = 2)
  layout(1)
}
export_plot("figure2_funnel_and_area", 11.5, 5.6, draw_cohort)

# Figure 3: heatmap and distribution
draw_opportunity <- function() {
  layout(matrix(c(1, 2), nrow = 1), widths = c(1.15, 1))
  base_par()

  par(mar = c(4.5, 4.2, 3.2, 1.0))
  heat_cols <- colorRampPalette(c(
    white, pal$cream, pal$gold, pal$orange, pal$red, pal$purple, pal$violet
  ))(100)
  image(
    x = 1:4, y = 1:7, z = t(daily_prop), col = heat_cols,
    axes = FALSE, xlab = "Activity state", ylab = "ICU DAY",
    main = "A  Daily activity-state heatmap"
  )
  axis(1, at = 1:4, labels = c("S0", "S1", "S2", "S3"), col = ink, col.axis = ink)
  axis(2, at = 1:7, labels = 1:7, col = ink, col.axis = ink)
  vals <- round(t(daily_prop), 1)
  for (xi in 1:4) {
    for (yi in 1:7) {
      text(xi, yi, labels = vals[xi, yi],
           col = ifelse(vals[xi, yi] > 55, white, ink), cex = 0.72)
    }
  }

  par(mar = c(3.8, 4.2, 3.2, 1.0))
  mro_counts <- c(266, 1689, 606, 145)
  mro_labels <- c("0", "1", "2", "3+")
  bp2 <- barplot(
    mro_counts, names.arg = mro_labels,
    col = c(pal$sand, pal$blue, pal$green, pal$orange), border = NA,
    ylab = "Stays", xlab = "Historical MRO-days",
    main = "B  MRO-day distribution", ylim = c(0, 2000)
  )
  text(
    bp2, mro_counts + 70,
    labels = format(mro_counts, big.mark = ","),
    col = ink, cex = 0.85
  )
  layout(1)
}
export_plot("figure3_heatmap_and_mro_distribution", 11.5, 5.0, draw_opportunity)

# Figure 4: full uncertainty, support and structured validation
draw_definition_support_validation <- function() {
  layout(
    matrix(c(1, 2, 3, 3), nrow = 2, byrow = TRUE),
    heights = c(1.08, 0.92)
  )
  par(oma = c(0.8, 0.5, 0.8, 0.5))
  base_par()

  # A: estimates and uncertainty; values occupy a dedicated right column.
  par(mar = c(5.2, 8.0, 3.4, 6.6))
  base_par()
  definition <- data.frame(
    label = c(
      "Strict,\nfull bootstrap",
      "Two-part,\nfull bootstrap",
      "Care-\ndocumentation\nadjusted",
      "Origin ICU-day\nadjusted",
      "One-day\ngrace"
    ),
    est = c(13.05, 13.50, 7.38, 13.53, 2.01),
    lo = c(8.25, 8.66, 3.65, 9.86, 0.64),
    hi = c(16.50, 16.92, 11.12, 17.20, 3.32),
    fill = c(pal$red, pal$purple, pal$teal, pal$slate, pal$green)
  )
  y <- rev(seq_len(nrow(definition)))
  plot(
    NA, xlim = c(0, 20), ylim = c(0.55, 5.85), yaxt = "n", bty = "l",
    xlab = "Difference in acute-system-free days",
    ylab = "", main = "A  Estimates and uncertainty"
  )
  axis(
    2, at = y, labels = definition$label, tick = FALSE, las = 1,
    cex.axis = 1.02, line = 1.2
  )
  segments(
    definition$lo, y, definition$hi, y,
    col = definition$fill, lwd = 5.0, lend = "round"
  )
  points(
    definition$est, y, pch = 21, bg = definition$fill,
    col = ink, cex = 1.65, lwd = 1.4
  )
  par(xpd = NA)
  text(
    21.0, y,
    labels = sprintf(
      "%.2f (%.2f-%.2f)",
      definition$est, definition$lo, definition$hi
    ),
    adj = 0, cex = 0.95, col = ink
  )
  par(xpd = FALSE)
  abline(v = 0, lty = 2, lwd = 1.2, col = ink)
  legend(
    "topright",
    legend = c("Full two-stage bootstrap", "Other 95% interval"),
    pch = 21, pt.bg = c(pal$red, pal$slate), col = ink,
    bty = "n", cex = 0.88, text.col = ink, pt.cex = 1.05,
    y.intersp = 1.1
  )

  # B: estimate versus effective support.
  par(mar = c(5.2, 4.9, 3.4, 1.2))
  base_par()
  support <- data.frame(
    label = c("Strict", "Sedation", "Sedation+doc", "Care adj.", "Grace", "Selection"),
    ess = c(157.8, 140.5, 139.3, 157.8, 1044.8, 68.0),
    est = c(13.05, 13.18, 13.02, 7.38, 2.01, 13.57),
    fill = c(pal$red, pal$green, pal$teal, pal$gold, pal$rose, pal$cyan)
  )
  plot(
    NA, xlim = c(50, 1400), ylim = c(0, 19), log = "x", bty = "l",
    xlab = "Effective Strategy-A sample size (log scale)",
    ylab = "Difference (days)",
    main = "B  Estimate versus effective support"
  )
  points(
    support$ess, support$est, pch = 21, bg = support$fill,
    col = ink, cex = sqrt(support$ess) / 10.8, lwd = 1.6
  )
  label_x <- c(58, 125, 265, 280, 590, 57)
  label_y <- c(14.6, 16.4, 10.4, 7.45, 3.0, 11.35)
  text(
    label_x, label_y, labels = support$label,
    col = ink, cex = 0.94, adj = 0
  )
  segments(
    label_x, label_y, support$ess, support$est,
    col = ink, lwd = 1.0
  )
  abline(h = 0, lty = 2, lwd = 1.2, col = ink)
  legend(
    "topright",
    legend = c("68", "158", "1045"),
    pch = 21, pt.bg = pal$blue, col = ink,
    pt.cex = sqrt(c(68, 158, 1045)) / 10.8,
    title = "Effective n", bty = "n", cex = 0.90, text.col = ink,
    y.intersp = 1.15
  )

  # C: full structured validation across the full row.
  par(mar = c(4.9, 10.2, 3.4, 2.0))
  base_par()
  validation <- data.frame(
    label = c("Direct structured marker", "Broader mobility/function", "Order history or above"),
    s1 = c(13.8, 19.9, 43.7),
    s3 = c(82.5, 83.9, 92.5),
    rr = c("RR 5.96", "RR 4.21", "RR 2.12")
  )
  yv <- rev(seq_len(nrow(validation)))
  plot(
    NA, xlim = c(0, 100), ylim = c(0.5, 3.8), yaxt = "n", bty = "l",
    xlab = "Candidate days with marker (%)",
    ylab = "", main = "C  Full structured validation"
  )
  axis(
    2, at = yv, labels = validation$label, tick = FALSE, las = 1,
    cex.axis = 1.02
  )
  segments(
    validation$s1, yv, validation$s3, yv,
    col = pal$sand, lwd = 9.0, lend = "round"
  )
  points(
    validation$s1, yv, pch = 21, bg = pal$blue,
    col = ink, cex = 1.8, lwd = 1.5
  )
  points(
    validation$s3, yv, pch = 21, bg = pal$green,
    col = ink, cex = 1.8, lwd = 1.5
  )
  text(
    validation$s1, yv - 0.28, labels = paste0(validation$s1, "%"),
    cex = 1.02, col = ink
  )
  text(
    validation$s3, yv + 0.28, labels = paste0(validation$s3, "%"),
    cex = 1.02, col = ink
  )
  mid <- (validation$s1 + validation$s3) / 2
  text(
    mid, yv, labels = validation$rr,
    cex = 1.03, font = 2, col = ink
  )
  legend(
    "topright",
    legend = c("S1", "S3"), pch = 21,
    pt.bg = c(pal$blue, pal$green), col = ink,
    bty = "n", cex = 1.00, text.col = ink, horiz = TRUE,
    pt.cex = 1.25
  )
  layout(1)
}
export_plot("figure4_lollipop_and_bubbles", 11.0, 8.3, draw_definition_support_validation)

# Figure 5: robustness dumbbell plot
rob <- data.frame(
  label = c(
    "Strict-policy reference", "+ prior-day sedation", "+ sedation/documentation",
    "Care-documentation\nadjusted", "One-day grace", "Selection standardized",
    "Earlier calendar eras", "Later calendar eras"
  ),
  est = c(13.05, 13.18, 13.02, 7.38, 2.01, 13.57, 10.66, 12.94),
  lo = c(8.25, 9.35, 9.14, 3.65, 0.64, 8.96, 3.45, 8.93),
  hi = c(16.50, 17.02, 16.90, 11.12, 3.32, 18.19, 17.87, 16.95),
  fill = c(pal$red, pal$green, pal$teal, pal$orange, pal$purple, pal$rose, pal$slate, pal$blue)
)
draw_robust <- function() {
  par(
    family = "sans", col.axis = ink, col.lab = ink, col.main = ink,
    mar = c(5.6, 12.0, 3.5, 8.5),
    cex.axis = 0.95, cex.lab = 1.05, cex.main = 1.25
  )
  y <- rev(seq_len(nrow(rob)))
  plot(
    NA, xlim = c(0, 30), ylim = c(0.55, nrow(rob) + 0.55), yaxt = "n", bty = "l",
    xlab = "Difference in acute-system-free days", ylab = "",
    main = "Robustness dumbbell plot"
  )
  for (guide in seq(1.5, nrow(rob) - 0.5, by = 1)) {
    abline(
      h = guide, col = adjustcolor(pal$sand, alpha.f = 0.42),
      lty = 3, lwd = 1.0
    )
  }
  abline(v = 13.05, lty = 2, lwd = 1.3, col = ink)
  axis(
    2, at = y, labels = rob$label, tick = FALSE, las = 1,
    cex.axis = 1.0, line = 0.8
  )
  segments(rob$lo, y, rob$hi, y, col = rob$fill, lwd = 5.0, lend = "round")
  points(
    rob$est, y, pch = 21, bg = rob$fill, col = ink,
    cex = 1.65, lwd = 1.4
  )
  par(xpd = NA)
  text(
    31.0, y,
    labels = sprintf("%.2f (%.2f-%.2f)", rob$est, rob$lo, rob$hi),
    adj = 0, cex = 0.95, col = ink
  )
  par(xpd = FALSE)
}
export_plot("figure5_robustness_dumbbell", 11.5, 8.2, draw_robust)

# Figure 6: diverging diagnostic bars and dilution area
draw_diagnostics <- function() {
  layout(matrix(c(1, 2), nrow = 1), widths = c(1.12, 1))
  base_par()

  par(mar = c(4.3, 7.2, 3, 1))
  vals <- c(-3.05, 1.32)
  lows <- c(-4.02, -2.44)
  highs <- c(-2.07, 5.08)
  cols <- c(pal$red, pal$teal)
  bp <- barplot(
    vals, names.arg = c("Missed turning", "Missed oral care"),
    col = cols, border = NA, horiz = TRUE, xlim = c(-6, 7),
    xlab = "Difference in days", main = "A  Diverging diagnostic comparisons"
  )
  abline(v = 0, lwd = 1.2, col = ink)
  segments(lows, bp, highs, bp, col = ink, lwd = 1.5)
  segments(lows, bp - 0.08, lows, bp + 0.08, col = ink, lwd = 1.5)
  segments(highs, bp - 0.08, highs, bp + 0.08, col = ink, lwd = 1.5)
  text(vals + ifelse(vals > 0, 0.35, -0.35), bp, labels = sprintf("%.2f", vals), col = ink, cex = 0.9)

  par(mar = c(4.3, 4.5, 3, 1))
  x <- c(0, 20, 40, 60)
  y <- c(3.00, 2.25, 1.86, 1.58)
  plot(
    x, y, type = "n", xlim = c(0, 60), ylim = c(0, 3.5), bty = "l",
    xlab = "Unrecorded opportunity dilution (%)",
    ylab = "Observed coefficient (days)",
    main = "B  Dilution area"
  )
  polygon(
    c(0, 20, 40, 60, 60, 0),
    c(3, 2.25, 1.86, 1.58, 0, 0),
    col = pal$cream, border = NA
  )
  lines(x, y, col = pal$orange, lwd = 3.2)
  points(x, y, pch = 21, bg = pal$orange, col = white, cex = 1.45)
  text(x, y + 0.22, labels = sprintf("%.2f", y), col = ink, cex = 0.85)
  abline(h = 3, lty = 2, col = ink)
  layout(1)
}
export_plot("figure6_negative_controls_and_dilution", 11.5, 5.0, draw_diagnostics)

message("CLINIC rule-version V3 R figures written to ", out_dir)
