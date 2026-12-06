const drawBaseline = drawChart;
drawChart = (ctx, count) => {
  if (count === 1) {
    drawBaseline(ctx, count);
    return;
  }
  ctx.clearRect(0, 0, 420, 240);
  months.forEach((month, index) => {
    ctx.fillStyle = "#111";
    ctx.textAlign = "center";
    ctx.fillText(month.label, 140 * (index + 0.5), 230);
  });
  for (const { key, color } of categories) {
    ctx.strokeStyle = color;
    ctx.setLineDash([4, 4]);
    ctx.beginPath();
    months.forEach((month, index) => {
      const x = 140 * (index + 0.5);
      const y = 210 - month[key] / 2 - (key === "transport" ? month.food : 0);
      const previous = months[index - 1];
      if (!month[key] || !previous?.[key]) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();
  }
  ctx.setLineDash([]);
};
