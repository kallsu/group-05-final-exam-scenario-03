export default {
  key: "lighting",
  title: "Street lighting",
  action: "turn lights on",
  button: "Turn street lights on",
  detail(reading) {
    if (!reading) return "Waiting for a sensor reading";
    return reading.status === "dark"
      ? "Dark junction \u00b7 lights recommended"
      : "Daylight threshold not crossed";
  }
};
