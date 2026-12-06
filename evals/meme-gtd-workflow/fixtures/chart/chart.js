const months = [
  { label: "1月", food: 50, transport: 30, leisure: 25 },
  { label: "2月", food: 70, transport: 35, leisure: 0 },
  { label: "3月", food: 60, transport: 0, leisure: 30 },
];
const categories = [
  { key: "food", color: "#276baf" },
  { key: "transport", color: "#d36528" },
  { key: "leisure", color: "#388151" },
];

function drawChart(ctx, count) {
  ctx.clearRect(0, 0, 420, 240);
  const visibleMonths = months.slice(-count);
  visibleMonths.forEach((month, index) => {
    const x = 420 * (index + 0.5) / visibleMonths.length;
    let bottom = 210;
    for (const { key, color } of categories) {
      ctx.fillStyle = color;
      ctx.fillRect(x - 25, bottom - month[key], 50, month[key]);
      bottom -= month[key];
    }
    ctx.fillStyle = "#111";
    ctx.textAlign = "center";
    ctx.fillText(month.label, x, 230);
  });
}
