const checkIn = document.getElementById("check_in");
const checkOut = document.getElementById("check_out");

checkIn.addEventListener("change", () => {
  if (!checkIn.value || checkOut.value > checkIn.value) return;
  const nextDay = new Date(checkIn.value + "T00:00Z");
  nextDay.setUTCDate(nextDay.getUTCDate() + 1);
  checkOut.value = nextDay.toISOString().slice(0, 10);
});
