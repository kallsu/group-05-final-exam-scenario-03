export default {
  key:"traffic", title:"Traffic signals", action:"extend green phase", button:"Extend green phase",
  detail(reading) {
    if (!reading) return 'Waiting for a sensor reading';
    return reading.status==="heavy" ? "Heavy traffic · extend green to 45 s" : "Normal traffic demand";
  }
};
