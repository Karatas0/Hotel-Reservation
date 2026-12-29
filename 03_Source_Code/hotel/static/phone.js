const phone = document.getElementById("phone");

function formatPhone() {
  const text = phone.value.replace(/[^0-9+]/g, "");
  if (text.startsWith("+") && !text.startsWith("+90")) {
    phone.value = "+" + text.replace(/\D/g, "").slice(0, 15);
    return;
  }
  const digits = text.replace("+90", "0").replace(/\D/g, "").replace(/^0+/, "");
  const groups = [digits.slice(0, 3), digits.slice(3, 6), digits.slice(6, 8), digits.slice(8, 10)];
  phone.value = text ? ["0", ...groups].filter(group => group).join(" ") : "";
}

phone.addEventListener("change", formatPhone);
phone.addEventListener("input", () => {
  if (phone.selectionStart === phone.value.length) formatPhone();
});
