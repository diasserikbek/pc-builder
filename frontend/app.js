const form = document.querySelector("#build-form");
const input = document.querySelector("#request");
const button = document.querySelector("#submit");
const result = document.querySelector("#result");

// The order parts are shown in, their labels, and the specs worth showing for each.
const PARTS = [
  { kind: "gpu", label: "Graphics", specs: (p) => `${p.vram_gb} GB of video memory` },
  { kind: "cpu", label: "Processor", specs: (p) => `${p.cores} cores, socket ${p.socket}` },
  { kind: "motherboard", label: "Motherboard", specs: (p) => `${p.chipset}, ${p.form_factor}` },
  {
    kind: "ram",
    label: "Memory",
    specs: (p) =>
      `${p.modules * p.capacity_per_module_gb} GB ${p.memory_type}, ${p.speed_mhz} MHz`,
  },
  { kind: "ssd", label: "Storage", specs: (p) => `${p.capacity_gb} GB, ${p.interface}` },
  {
    kind: "psu",
    label: "Power supply",
    specs: (p) => (p.efficiency ? `${p.wattage_w} W, ${p.efficiency}` : `${p.wattage_w} W`),
  },
];

const QUESTIONS = {
  budget: "Add how much you can spend, for example “до 500к”.",
  use: "Add what you'll use the PC for: games, studying, programming.",
};

// What to show when the API answers with an error, by HTTP status.
const ERRORS = {
  422: [
    "This message couldn't be read",
    "Describe the PC in other words: what it's for and how much you can spend.",
  ],
  503: ["The service is unavailable", "Your message wasn't read. Try again in a minute."],
  other: ["The build didn't load", "Check your connection, then press the button again."],
};

form.addEventListener("submit", async (event) => {
  event.preventDefault(); // without this, the browser would reload the page
  button.disabled = true;
  button.textContent = "Building…";

  try {
    const answer = await requestBuild(input.value);
    showAnswer(answer);
  } catch (error) {
    console.error(error);
    const [title, advice] = ERRORS[error.status] ?? ERRORS.other;
    result.replaceChildren(element("h2", "", title), element("p", "message", advice));
  } finally {
    button.disabled = false;
    button.textContent = "Build my PC";
  }
});

/** Send the text to our API and return its JSON answer. */
async function requestBuild(text) {
  const response = await fetch("/build", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text: text }),
  });
  if (!response.ok) {
    const error = new Error(`The API answered with status ${response.status}`);
    error.status = response.status;
    throw error;
  }
  return response.json();
}

/** Show one of the three outcomes the API can return. */
function showAnswer(answer) {
  result.replaceChildren(); // clear the previous answer

  if (answer.status === "needs_info") {
    result.append(element("h2", "", "One more thing before we can build it"));
    for (const item of answer.missing) {
      result.append(element("p", "message", QUESTIONS[item]));
    }
  } else if (answer.status === "no_build") {
    result.append(
      element("h2", "", "No PC fits this budget"),
      element("p", "message", "Try a bigger budget. The catalog is still small, so cheaper parts may be missing."),
    );
  } else {
    showBuild(answer);
  }

  for (const warning of answer.warnings) {
    result.append(element("p", "warning", warning));
  }
}

function showBuild(answer) {
  const bar = element("div", "bar");
  bar.setAttribute("aria-hidden", "true"); // the list below says the same in words
  const list = element("ul", "parts");

  for (const { kind, label, specs } of PARTS) {
    const part = answer.build[kind];
    if (part === null) continue; // an office PC may have no graphics card

    const segment = element("span");
    segment.style.flex = part.price_kzt; // a part that costs twice as much is twice as wide
    segment.style.setProperty("--part", `var(--${kind})`);
    bar.append(segment);

    const row = element("li");
    row.style.setProperty("--part", `var(--${kind})`);
    const name = element("span", "name", part.name);
    name.append(element("span", "specs", specs(part)));
    row.append(
      element("span", "swatch"),
      element("span", "kind", label),
      name,
      element("span", "price", formatPrice(part.price_kzt)),
    );
    list.append(row);
  }

  result.append(
    element("h2", "", `Your PC costs ${formatPrice(answer.total_price_kzt)}`),
    bar,
    list,
    element("p", "price-note", "Prices are approximate. Check them in the shop before you buy."),
  );
}

/** Create an element. textContent shows the text as is, so it can never run as HTML. */
function element(tag, className = "", text = "") {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
}

/** 500000 -> "500 000 ₸" */
function formatPrice(tenge) {
  return `${tenge.toLocaleString("ru-RU")} ₸`;
}
