const phone = document.getElementById("phone");
const country = document.getElementById("country_code");

function readCountryCode() {
  const text = phone.value.replace(/[^0-9+]/g, "");
  if (!text.startsWith("+")) return;
  const codes = [...country.options].map(option => option.value);
  const code = codes.find(option => text.startsWith(option));
  if (!code) return;
  country.value = code;
  phone.value = text.slice(code.length);
}

function formatPhone() {
  readCountryCode();
  const isTurkish = country.value === "+90";
  const digits = phone.value.replace(/\D/g, "");
  if (isTurkish) {
    const number = digits.replace(/^0+/, "");
    const groups = [number.slice(0, 3), number.slice(3, 6), number.slice(6, 8), number.slice(8, 10)];
    phone.value = groups.filter(group => group).join(" ");
  } else {
    phone.value = digits.slice(0, 12);
  }
  phone.pattern = isTurkish ? "5[0-9]{2} [0-9]{3} [0-9]{2} [0-9]{2}" : "[0-9]{6,12}";
  phone.placeholder = isTurkish ? "5xx xxx xx xx" : "Phone number";
}

country.addEventListener("change", formatPhone);
phone.addEventListener("change", formatPhone);
phone.addEventListener("input", () => {
  if (phone.selectionStart === phone.value.length && !phone.value.startsWith("+")) formatPhone();
});
formatPhone();
