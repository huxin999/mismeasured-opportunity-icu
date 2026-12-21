# Rebuild CLINIC V4 Figures 1 and 4 with the approved review revisions.

out_dir <- "manuscript/CLINIC_V4/figures"
dir.create(out_dir, recursive = TRUE, showWarnings = FALSE)

palette <- list(
  ink = "#242424",
  orange = "#E1762F",
  crimson = "#AC3940",
  pale_yellow = "#FBE184",
  yellow = "#F2C81C",
  teal = "#008C8C",
  cyan = "#28B6D1",
  lime = "#C5E354",
  green = "#72BA28",
  sage = "#A7BB81",
  purple = "#8D4C89",
  blue = "#3283A6",
  slate = "#3E5B85",
  rose = "#E73F62",
  pink = "#E29099",
  light_gray = "#E4E4E4",
  white = "#FFFFFF"
)

ink <- palette$ink
white <- palette$white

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

# Figure 1: revised technical roadmap
draw_roadmap <- function() {
  par(mar = c(0.5, 0.5, 0.5, 0.5), family = "sans")
  plot.new()
  plot.window(xlim = c(0, 1), ylim = c(0, 1))

  box_set <- function(x, y, w, h, title, body, fill, text_col = ink,
                      title_cex = 1.02, body_cex = 0.82) {
    rect(x, y, x + w, y + h, col = fill, border = ink, lwd = 1.4)
    text(x + w / 2, y + h * 0.68, title, col = text_col,
         cex = title_cex, font = 2)
    text(x + w / 2, y + h * 0.34, body, col = text_col, cex = body_cex)
  }
  arrow_set <- function(x0, y0, x1, y1) {
    arrows(x0, y0, x1, y1, length = 0.075, lwd = 1.5, col = ink)
  }

  text(0.5, 0.965,
       "CLINIC V4 technical roadmap: validation, target-trial inference and interpretation boundaries",
       col = ink, cex = 1.12, font = 2)

  # Row 1
  box_set(
    0.025, 0.69, 0.295, 0.20,
    "Data and cohort construction",
    "MIMIC-IV v3.1\n31,119 -> 27,975 -> 5,363 candidate stays\n2,706 record-complete stays",
    "#D9EAF3", ink
  )
  box_set(
    0.3525, 0.69, 0.295, 0.20,
    "Candidate-day documentation",
    "3,699 candidate days\nS0-S3; S2 kept separate\nNo clinician-confirmed session",
    palette$sage, ink
  )
  box_set(
    0.68, 0.69, 0.295, 0.20,
    "Full structured validation",
    "All 3,699 days\nDirect marker: 13.8% vs 82.5%\nMRO sensitivity: 90.2% -> 77.7%",
    palette$pale_yellow, ink
  )

  # Row 2
  box_set(
    0.025, 0.39, 0.295, 0.19,
    "90-day outcomes",
    "Acute-system-free days\nIndex-only comparison\n25.49-day nursing envelope",
    "#F6D7DB", ink
  )
  box_set(
    0.3525, 0.39, 0.295, 0.19,
    "Uncertainty propagation",
    "1,000 full two-stage bootstraps\nRefit adherence, weights and models\nFixed-weight sensitivity retained",
    "#D8E8C0", ink
  )
  box_set(
    0.68, 0.39, 0.295, 0.19,
    "Policy and sensitivity analyses",
    "Strict versus one-day grace\nCare-documentation diagnostics\nOrigin-day adjustment",
    "#F8D9C5", ink
  )

  # Row 3
  box_set(
    0.14, 0.08, 0.72, 0.18,
    "Calibrated interpretation",
    paste0(
      "Stable finding: bed-level documentation gap within algorithm-defined windows\n",
      "Strict association: 13.05 days (8.25-16.50), limited support; grace strategy: 2.01 days\n",
      "Documentation does not establish delivered care or a general rehabilitation benefit"
    ),
    palette$blue, white, title_cex = 1.04, body_cex = 0.78
  )

  arrow_set(0.320, 0.79, 0.3525, 0.79)
  arrow_set(0.6475, 0.79, 0.68, 0.79)
  arrow_set(0.1775, 0.69, 0.1775, 0.58)
  arrow_set(0.50, 0.69, 0.50, 0.58)
  arrow_set(0.8275, 0.69, 0.8275, 0.58)
  arrow_set(0.320, 0.485, 0.3525, 0.485)
  arrow_set(0.6475, 0.485, 0.68, 0.485)
  arrow_set(0.50, 0.39, 0.50, 0.26)
}

export_plot("figure1_technical_roadmap", 13.0, 6.7, draw_roadmap)

# Figure 4: uncertainty, support and full structured validation
draw_definition_support_validation <- function() {
  layout(matrix(c(1, 2, 3), nrow = 1), widths = c(1.12, 1, 1.05))
  par(family = "sans", col.axis = ink, col.lab = ink, col.main = ink,
      fg = ink, las = 1)

  # Panel A
  par(mar = c(4.7, 8.7, 3.2, 1.1))
  definition <- data.frame(
    label = c(
      "Strict, full bootstrap",
      "Two-part, full bootstrap",
      "Care-documentation adj.",
      "Origin ICU-day adj.",
      "One-day grace"
    ),
    est = c(13.05, 13.50, 7.38, 13.53, 2.01),
    lo = c(8.25, 8.66, 3.65, 9.86, 0.64),
    hi = c(16.50, 16.92, 11.12, 17.20, 3.32),
    fill = c(
      palette$crimson, palette$purple, palette$teal,
      palette$slate, palette$green
    ),
    method = c("full", "full", "model", "model", "fixed")
  )
  y <- rev(seq_len(nrow(definition)))
  plot(
    NA, xlim = c(0, 20), ylim = c(0.5, 5.8), yaxt = "n", bty = "l",
    xlab = "Difference in acute-system-free days",
    ylab = "", main = "A  Estimates and uncertainty"
  )
  axis(2, at = y, labels = definition$label, tick = FALSE, las = 1, cex.axis = 0.82)
  segments(definition$lo, y, definition$hi, y,
           col = definition$fill, lwd = 3)
  points(definition$est, y, pch = 21, bg = definition$fill,
         col = white, cex = 1.35)
  text(definition$hi + 0.35, y,
       labels = sprintf("%.2f (%.2f-%.2f)",
                        definition$est, definition$lo, definition$hi),
       cex = 0.68, col = ink)
  abline(v = 0, lty = 2, col = ink)
  legend(
    "bottomright",
    legend = c("Full two-stage bootstrap", "Other 95% interval"),
    pch = 21, pt.bg = c(palette$crimson, palette$slate),
    col = white, bty = "n", cex = 0.68, text.col = ink, pt.cex = 1.0
  )

  # Panel B
  par(mar = c(4.7, 4.7, 3.2, 1.2))
  support <- data.frame(
    label = c("Strict", "Sedation", "Sedation+doc", "Care adj.",
              "Grace", "Selection"),
    ess = c(157.8, 140.5, 139.3, 157.8, 1044.8, 68.0),
    est = c(13.05, 13.18, 13.02, 7.38, 2.01, 13.57),
    fill = c(
      palette$crimson, palette$green, palette$teal, palette$yellow,
      palette$rose, palette$cyan
    )
  )
  bubble_border <- c(white, white, white, ink, white, ink)
  plot(
    NA, xlim = c(50, 1400), ylim = c(0, 19), log = "x", bty = "l",
    xlab = "Effective Strategy-A sample size (log scale)",
    ylab = "Difference (days)",
    main = "B  Estimate versus effective support"
  )
  points(
    support$ess, support$est, pch = 21,
    bg = support$fill, col = bubble_border,
    cex = sqrt(support$ess) / 12, lwd = 1.2
  )
  label_x <- c(62, 145, 145, 220, 650, 78)
  label_y <- c(14.8, 16.2, 10.4, 7.5, 2.8, 11.4)
  text(label_x, label_y, labels = support$label, col = ink, cex = 0.68)
  segments(label_x, label_y, support$ess, support$est, col = ink, lwd = 0.8)
  abline(h = 0, lty = 2, col = ink)
  legend(
    "topright",
    legend = c("68", "158", "1045"),
    pch = 21, pt.bg = palette$blue, col = white,
    pt.cex = sqrt(c(68, 158, 1045)) / 12,
    title = "Effective n", bty = "n", cex = 0.66, text.col = ink
  )

  # Panel C
  par(mar = c(4.7, 9.2, 3.2, 1.2))
  validation <- data.frame(
    label = c(
      "Direct structured marker",
      "Broader mobility/function",
      "Order history or above"
    ),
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
  axis(2, at = yv, labels = validation$label, tick = FALSE, las = 1, cex.axis = 0.80)
  segments(validation$s1, yv, validation$s3, yv, col = palette$light_gray, lwd = 4)
  points(validation$s1, yv, pch = 21, bg = palette$blue, col = white, cex = 1.45)
  points(validation$s3, yv, pch = 21, bg = palette$green, col = white, cex = 1.45)
  text(validation$s1, yv - 0.25, labels = paste0(validation$s1, "%"),
       cex = 0.67, col = ink)
  text(validation$s3, yv + 0.25, labels = paste0(validation$s3, "%"),
       cex = 0.67, col = ink)
  text(51, yv, labels = validation$rr, cex = 0.70, col = ink)
  legend(
    "bottomright",
    legend = c("S1", "S3"), pch = 21,
    pt.bg = c(palette$blue, palette$green), col = white,
    bty = "n", cex = 0.72, text.col = ink
  )

  layout(1)
}

export_plot(
  "figure4_lollipop_and_bubbles",
  14.0, 5.6, draw_definition_support_validation
)

message("Rebuilt CLINIC V4 Figures 1 and 4.")
