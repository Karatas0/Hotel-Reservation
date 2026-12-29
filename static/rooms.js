const SIDES = {
  garden: { view: "Garden", sun: "In the morning" },
  city: { view: "City", sun: "In the afternoon" },
  courtyard: { view: "Courtyard", sun: "No direct sun" },
};
const GARDEN_ROOMS = ["106", "107", "203", "204", "205", "206", "303", "304", "305", "402"];
const CORNER = 600;
const $ = id => document.getElementById(id);
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
let floors = [];
let chosenSide = null;
let lastSearch = 0;
let lights = [];

function sideOf(room) {
  if (room.floor <= 0) return "courtyard";
  return GARDEN_ROOMS.includes(room.room_number) ? "garden" : "city";
}

const levelOf = room => Math.max(0, floors.indexOf(room.floor));
const levelTop = level => 414 - level * 64;

function wallsOf(level) {
  if (level <= 3) return [230, 970];
  return level === 4 ? [310, 890] : [440, 760];
}

function drawBuilding(rooms) {
  floors = [0, ...new Set(rooms.map(room => room.floor).filter(floor => floor > 0).sort((a, b) => a - b))];
  const top = floors.length - 1;
  const sky = Math.min(-100, levelTop(top) - 100);
  $("hotel").setAttribute("viewBox", `70 ${sky} 1060 ${530 - sky}`);
  let walls = `<g class="floor" style="--floor:0">
    <rect x="230" y="414" width="740" height="66" fill="#a8946d"/>
    <path d="M556 480v-34q44-34 88 0v34z" fill="#143c4a"/><path d="M600 434v46" stroke="#d8cfb9" stroke-width="3"/>
    ${[690, 760, 830, 900].map(x => `<path d="M${x} 480v-30q22-24 44 0v30z" fill="#7d6a49"/>`).join("")}</g>`;
  for (let level = 1; level <= top; level++) {
    const [left, right] = wallsOf(level);
    const y = levelTop(level);
    walls += `<g class="floor" style="--floor:${level}">
      <rect x="${left}" y="${y}" width="${right - left}" height="64" fill="#b9a67f"/>
      <rect class="garden-sun" x="${left}" y="${y}" width="${CORNER - left}" height="64" fill="#f6e3b4"/>
      <rect class="city-sun" x="${CORNER}" y="${y}" width="${right - CORNER}" height="64" fill="#f6e3b4"/>
      <rect x="${left - 6}" y="${y - 4}" width="${right - left + 12}" height="8" fill="${level === top ? "#143c4a" : "#e9ddc0"}"/>
      <path d="M${CORNER} ${y + 4}v60" stroke="#8d7b57" stroke-width="2"/></g>`;
  }
  if (top === 5 && !rooms.some(room => levelOf(room) === 5 && sideOf(room) === "garden")) {
    walls += `<text class="floor" style="--floor:5" x="520" y="135" text-anchor="middle" font-size="21" font-weight="600" fill="#143c4a">SBTÜ Hotel</text>`;
  }
  $("building").innerHTML = walls;
}

function drawRooms(rooms) {
  $("rooms").innerHTML = rooms.map(room => {
    const side = sideOf(room);
    const level = levelOf(room);
    const neighbours = rooms.filter(other => levelOf(other) === level && sideOf(other) === side);
    let [left, right] = wallsOf(level);
    if (side === "courtyard") [left, right] = [250, 530];
    else if (side === "garden") right = CORNER;
    else left = CORNER;
    const cell = (right - left - 16) / neighbours.length;
    const width = Math.min(cell * 0.82, 150);
    const x = left + 8 + cell * neighbours.indexOf(room) + (cell - width) / 2;
    const y = levelTop(level) + 14;
    const panes = Math.max(2, Math.round(width / 34));
    const lines = Array.from({ length: panes - 1 }, (_, i) => width * (i + 1) / panes)
      .filter(line => Math.abs(line - width / 2) > 22).map(line => `M${x + line} ${y}v40`).join("");
    return `<g class="floor" style="--floor:${level}"><g class="room" id="room${room.room_id}">
      <rect class="glass" x="${x}" y="${y}" width="${width}" height="40"/><path class="pane" d="${lines}"/>
      <rect class="frame" x="${x}" y="${y}" width="${width}" height="40" rx="2"/>
      <text x="${x + width / 2}" y="${y + 27}"></text></g></g>`;
  }).join("");
  rooms.forEach(room => { $("room" + room.room_id).querySelector("text").textContent = room.room_number; });
}

function showFreeRooms(rooms, search) {
  lights = rooms.map((room, order) => setTimeout(
    () => $("room" + room.room_id).classList.toggle("free", room.is_free), calm ? 0 : order * 45,
  ));
  rooms.forEach(room => {
    const element = $("room" + room.room_id);
    element.onclick = room.is_free ? () => choose(room, search) : null;
    element.onkeydown = room.is_free ? event => { if (event.key === "Enter") choose(room, search); } : null;
    element.setAttribute("aria-label", `Room ${room.room_number}, ${room.type_name}, ${room.is_free ? "free" : "not free"}`);
    element.setAttribute("role", room.is_free ? "button" : "img");
    element.setAttribute("tabindex", room.is_free ? 0 : -1);
  });
}

function money(amount) {
  return amount.toLocaleString("en", { maximumFractionDigits: 2 }) + " TL";
}

function choose(room, search) {
  document.querySelector(".room.chosen")?.classList.remove("chosen");
  $("room" + room.room_id).classList.add("chosen");
  chosenSide = sideOf(room);
  $("view").classList.remove("open");
  setTimeout(() => {
    for (const side in SIDES) $(side + "View").style.display = side === chosenSide ? "" : "none";
    moveSun();
    $("view").classList.add("open");
  }, calm ? 0 : 450);

  $("room_number").textContent = room.room_number;
  $("type_name").textContent = room.type_name;
  $("floor").textContent = room.floor || "Ground";
  $("side").textContent = SIDES[chosenSide].view;
  $("sunlight").textContent = SIDES[chosenSide].sun;
  $("capacity").textContent = room.capacity;
  $("arrival").textContent = `${search.check_in} ${search.check_in_time}`;
  $("departure").textContent = `${search.check_out} ${search.check_in_time}`;
  $("days").textContent = search.days;
  $("price").textContent = money(Number(room.base_price));
  $("total").textContent = money(room.base_price * search.days);
  $("extra").textContent = money(Number(room.base_price));
  $("hint").hidden = true;
  $("details").hidden = false;
  if ($("book")) {
    const fields = $("book").elements;
    fields.room_id.value = room.room_id;
    fields.check_in.value = search.check_in;
    fields.check_in_time.value = search.check_in_time;
    fields.check_out.value = search.check_out;
    fields.people.value = search.people;
    $("book").hidden = false;
  }
}

function clearRooms() {
  lights.forEach(clearTimeout);
  document.querySelectorAll(".room").forEach(room => {
    room.classList.remove("chosen", "free");
    room.onclick = room.onkeydown = null;
  });
  $("view").classList.remove("open");
  $("hint").hidden = false;
  $("details").hidden = true;
  if ($("book")) $("book").hidden = true;
}

async function searchRooms() {
  const thisSearch = ++lastSearch;
  const search = Object.fromEntries(new FormData($("search")));
  const query = new URLSearchParams(search);
  clearRooms();
  try {
    const response = await fetch("/api/rooms?" + query);
    const data = await response.json();
    if (thisSearch !== lastSearch) return;
    if (!response.ok) {
      $("result").textContent = data.error;
      return;
    }
    history.replaceState(null, "", "?" + query);
    if (!$("rooms").children.length) {
      drawBuilding(data.rooms);
      drawRooms(data.rooms);
      moveSun();
      playSun(7, 10, 2.5);
      if (!calm) await new Promise(done => setTimeout(done, 1300));
      if (thisSearch !== lastSearch) return;
    }
    search.days = data.days;
    showFreeRooms(data.rooms, search);
    const free = data.rooms.filter(room => room.is_free).length;
    $("result").textContent = free
      ? `${free} ${free === 1 ? "room is" : "rooms are"} free for ${data.days} ${data.days === 1 ? "day" : "days"}.`
      : "No free room for these dates.";
  } catch {
    $("result").textContent = "The rooms could not be loaded. Please try again.";
  }
}

function moveSun() {
  const hour = Number($("hour").value);
  const day = (hour - 7) / 12;
  const garden = Math.min(1, Math.max(0, 13.5 - hour));
  const city = Math.min(1, Math.max(0, hour - 12.5));
  const dusk = Math.max(0, (hour - 16) / 3);
  const setOpacity = (selector, value) => document.querySelectorAll(selector).forEach(item => { item.style.opacity = value; });
  $("sun").setAttribute("transform", `translate(${120 + day * 960} ${390 - Math.sin(day * Math.PI) * 400})`);
  setOpacity(".dawn", Math.max(0, (10 - hour) / 3));
  setOpacity(".dusk", dusk);
  setOpacity("#evening, #viewEvening", dusk * 0.4);
  setOpacity(".garden-sun", garden);
  setOpacity(".city-sun", city * (1 - dusk * 0.35));
  setOpacity("#viewSun", { garden, city }[chosenSide] || 0);
  $("clock").textContent = `${String(Math.floor(hour)).padStart(2, "0")}:${String(hour % 1 * 60).padStart(2, "0")}`;
}

function playSun(from, to, seconds) {
  if (calm) {
    $("hour").value = to;
    moveSun();
    return;
  }
  const start = performance.now();
  requestAnimationFrame(function step(now) {
    const part = Math.min(1, Math.max(0, now - start) / seconds / 1000);
    $("hour").value = from + (to - from) * part;
    moveSun();
    if (part < 1) requestAnimationFrame(step);
  });
}

$("search").onsubmit = event => {
  event.preventDefault();
  searchRooms();
};
$("hour").oninput = moveSun;
$("play").onclick = () => playSun(7, 19, 9);
moveSun();
searchRooms();
