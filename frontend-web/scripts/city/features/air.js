export default {
  key: "air",
  title: "Air quality",
  action: "show poor-air warning",
  button: "Show poor-air warning",

  detail(reading) {
    if (!reading) return "Waiting for an AQI reading";
    if (reading.status === "poor air") return "Poor air · public warning recommended";
    if (reading.status === "normal") return "Below the warning threshold";
    return "Air-quality status unavailable";
  }
};