function dayText(daysFromToday) {
  const day = new Date();
  day.setDate(day.getDate() + daysFromToday);
  return day.toLocaleDateString("sv-SE");
}

const pageQuery = new URLSearchParams(location.search);
document.getElementById("check_in").value = pageQuery.get("check_in") || dayText(0);
const currentHour = String(new Date().getHours()).padStart(2, "0") + ":00";
document.getElementById("check_in_time").value =
  pageQuery.get("check_in_time") || (currentHour > "14:00" ? currentHour : "14:00");
document.getElementById("check_out").value = pageQuery.get("check_out") || dayText(1);
document.getElementById("people").value = pageQuery.get("people") || 1;

window.fetch = async (url) => {
  const query = new URL(url, location.origin).searchParams;
  const checkIn = query.get("check_in");
  const checkOut = query.get("check_out");
  const time = query.get("check_in_time");
  if (!checkIn || !checkOut || !time) {
    return Response.json({ error: "Please choose the dates and the check-in time." }, { status: 400 });
  }
  if (!(dayText(0) <= checkIn && checkIn < checkOut)) {
    return Response.json({ error: "Check-in cannot be in the past and check-out must be after check-in." }, { status: 400 });
  }
  if (checkIn === dayText(0) && time < currentHour) {
    return Response.json(
      { error: "This check-in time has already passed. Please choose a later time." },
      { status: 400 },
    );
  }
  if (checkOut > dayText(365)) {
    return Response.json({ error: "Rooms can be booked for the next 365 days only." }, { status: 400 });
  }
  const people = Number(query.get("people"));
  if (!(people >= 1 && people <= 20)) {
    return Response.json({ error: "The number of guests must be between 1 and 20." }, { status: 400 });
  }
  if (document.querySelector('a[href="login.html"]')) sessionStorage.setItem("lastSearch", "?" + query);
  const takenRooms = bookedDates
    .filter(([room, start, end]) => start < `${checkOut} ${time}` && end > `${checkIn} ${time}`)
    .map(([room]) => room);
  const rooms = allRooms.map((room) => ({
    ...room,
    is_free: room.is_free && room.capacity >= people && !takenRooms.includes(room.room_number),
  }));
  return Response.json({ days: Math.round((new Date(checkOut) - new Date(checkIn)) / 86400000), rooms });
};
