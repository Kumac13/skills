const drawBaseline = drawChart;
drawChart = (ctx, count) => {
  drawBaseline(ctx, count);
  if (count === 1) return;
  for (const { key, color } of categories) {
    ctx.strokeStyle = color;
    ctx.setLineDash([4, 4]);
    for (let index = 1; index < months.length; index++) {
      const left = months[index - 1][key];
      const right = months[index][key];
      if (!left || !right) continue;
      ctx.beginPath();
      ctx.moveTo(140 * (index - 0.5) + 25, 210 - left / 2);
      ctx.lineTo(140 * (index + 0.5) - 25, 210 - right / 2);
      ctx.stroke();
    }
  }
  ctx.setLineDash([]);
};
