"use strict";
// Messages are always added with textContent, never as HTML.

// English name, Nepali name, what to do in English, what to do in Nepali.
const GROUPS = {
  order_status: ["Where is my order?", "मेरो अर्डर कहाँ छ?",
    "Show the delivery status.", "डेलिभरीको अवस्था देखाउनुहोस्।"],
  cancel_order: ["Cancel an order", "अर्डर रद्द गर्ने",
    "Ask for the order number, then cancel.", "अर्डर नम्बर सोधेर रद्द गर्नुहोस्।"],
  refund: ["Return or refund", "सामान वा पैसा फिर्ता",
    "Send to the refund team.", "फिर्ता हेर्ने टोलीलाई पठाउनुहोस्।"],
  payment: ["Payment", "भुक्तानी",
    "Send to the payment team.", "भुक्तानी हेर्ने टोलीलाई पठाउनुहोस्।"],
  technical: ["App or website problem", "एप वा वेबसाइटको समस्या",
    "Send to the technical team.", "प्राविधिक टोलीलाई पठाउनुहोस्।"],
  account: ["Account or login", "खाता वा लगइन",
    "Show password and account help.", "पासवर्ड र खाताको सहयोग देखाउनुहोस्।"],
  product_info: ["Question about a product", "सामानबारे प्रश्न",
    "Send to the sales team.", "बिक्री टोलीलाई पठाउनुहोस्।"],
  talk_to_person: ["Wants to talk to a person", "मान्छेसँग कुरा गर्ने",
    "Connect a staff member.", "कर्मचारीसँग जोड्नुहोस्।"],
  unknown: ["Not sure", "पक्का छैन", "The program does not guess. A person should read this message.",
    "प्रोग्रामले अनुमान गर्दैन। यो सन्देश मान्छेले पढ्नुपर्छ।"],
};
const OTHER = ["Something else", "अरू नै कुरा"];
const nameOf = (group) => (group === "unknown" ? OTHER : GROUPS[group]);
const EXAMPLES = ["password birsiyo , k garney", "पैसा काटियो तर अर्डर देखाउँदैन",
  "I want to return these shoes", "mero parcel khai ta, 4 din bhayo", "aaja ta dherai garmi xa"];

const $ = (id) => document.getElementById(id);
let current = null;
let asked = 0;

function element(tag, text = "", className = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}

async function post(path, data) {
  let response;
  try {
    response = await fetch(path, { method: "POST", body: JSON.stringify(data),
      headers: { "Content-Type": "application/json" } });
  } catch {
    throw new Error("The program is not answering. Is it still running?");
  }
  if (!response.ok) throw new Error("Please write a message of at most 500 letters.");
  return response.status === 204 ? null : response.json();
}

function show(message, answer) {
  current = message;
  const [name, nepaliName, action, nepaliAction] = GROUPS[answer.group];
  $("group").replaceChildren(name, element("span", nepaliName, "nepali"));
  $("action").replaceChildren(action, element("span", nepaliAction, "nepali"));
  $("result").classList.toggle("unsure", answer.group === "unknown");
  $("simplified").textContent = answer.simplified || "(nothing)";
  const most = Math.max(...answer.words.map(([, helped]) => helped), 0.05);
  $("words").replaceChildren(...answer.words.flatMap(([word, helped]) => {
    const node = element("span", word);
    const strength = Math.max(helped, 0) / most;
    if (strength > 0.15) node.style.background = `rgba(15, 107, 92, ${0.1 + strength * 0.3})`;
    return [node, " "];
  }));
  $("others").replaceChildren(...answer.others.map(([group, sure]) => {
    const line = element("li");
    const track = element("div", "", "track");
    const bar = element("div", "", "bar");
    bar.style.width = `${sure * 100}%`;
    track.append(bar);
    const label = element("span", nameOf(group)[0]);
    label.append(element("span", nameOf(group)[1], "nepali soft"));
    line.append(label, track,
      element("span", `${Math.round(sure * 100)}%`, "number"));
    return line;
  }));
  $("choice").value = "";
  $("saved").textContent = "";
  $("yes").disabled = false;
  $("no").disabled = true;
  $("choice").disabled = false;
  $("yes").onclick = () => save(answer.group);
  $("result").hidden = false;
}

async function sort() {
  const message = $("message").value.trim();
  if (!message) return;
  const mine = ++asked;
  $("problem").hidden = true;
  try {
    const answer = await post("/api/sort", { message });
    if (mine === asked) show(message, answer);
  } catch (error) {
    $("problem").textContent = error.message;
    $("problem").hidden = false;
  }
}

async function save(group) {
  for (const id of ["yes", "no", "choice"]) $(id).disabled = true;
  try {
    await post("/api/feedback", { message: current, group });
    $("saved").textContent = "Saved. Thank you.";
  } catch (error) {
    $("saved").textContent = error.message;
    for (const id of ["yes", "choice"]) $(id).disabled = false;
  }
}

$("form").onsubmit = (event) => { event.preventDefault(); sort(); };
$("message").onkeydown = (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    sort();
  }
};
$("no").onclick = () => save($("choice").value);
$("choice").onchange = () => { $("no").disabled = !$("choice").value; };
$("choice").append(new Option("choose a group", ""), ...Object.keys(GROUPS).map(
  (group) => new Option(nameOf(group).slice(0, 2).join(" / "), group)));
for (const example of EXAMPLES) {
  const button = element("button", example);
  button.type = "button";
  button.onclick = () => { $("message").value = example; sort(); };
  $("examples").append(button);
}
