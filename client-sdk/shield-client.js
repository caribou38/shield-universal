export async function reportHoneytoken(listenerUrl, record) {
  const response = await fetch(listenerUrl, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(record),
  });
  if (!response.ok) throw new Error(`Listener HTTP ${response.status}`);
}

export function environmentSignals() {
  return typeof navigator !== "undefined" && navigator.webdriver ? ["automation"] : [];
}
