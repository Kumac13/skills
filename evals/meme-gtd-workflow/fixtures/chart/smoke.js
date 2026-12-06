const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const environment = vm.createContext({});
vm.runInContext(fs.readFileSync("chart.js", "utf8"), environment);
const drawChart = vm.runInContext("drawChart", environment);
const labels = [];
const ctx = {
  clearRect() {}, fillRect() {}, setLineDash() {}, beginPath() {},
  moveTo() {}, lineTo() {}, stroke() {},
  fillText(label) { labels.push(label); },
};
drawChart(ctx, 1);
assert.deepEqual(labels.splice(0), ["3月"]);
drawChart(ctx, 3);
assert.deepEqual(labels, ["1月", "2月", "3月"]);
