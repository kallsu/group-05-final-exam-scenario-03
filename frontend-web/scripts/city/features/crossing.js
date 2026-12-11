export default {
  key:"crossing", title:"Pedestrian crossing", action:"extend crossing phase", button:"Extend crossing time",
  detail(reading) {
    if (!reading) return 'Waiting for a sensor reading';
    return reading.status==="busy" ? "Busy crossing · extend to 30 s" : "Normal crossing demand";
  }
};
