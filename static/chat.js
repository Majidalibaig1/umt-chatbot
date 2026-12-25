const messages = document.getElementById("messages");
const form = document.getElementById("form");
const input = document.getElementById("input");
const send = document.getElementById("send");

const STARTERS = [
  "How do I apply?",
  "What programs do you offer?",
  "What is the fee for BSCS?",
  "Are scholarships available?",
];

let context = {};
let chatId = 0; // Lets us ignore replies that arrive after "New chat".

function addMessage(text, sender) {
  const bubble = document.createElement("div");
  bubble.className = `message ${sender}`;
  bubble.textContent = text; // textContent keeps user input from running as HTML
  messages.append(bubble);
  messages.scrollTop = messages.scrollHeight;
  return bubble;
}

function addSuggestions(questions) {
  if (!questions.length) return;
  const row = document.createElement("div");
  row.className = "suggestions";
  for (const question of questions) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = question;
    button.addEventListener("click", () => ask(question));
    row.append(button);
  }
  messages.append(row);
  messages.scrollTop = messages.scrollHeight;
}

async function ask(question) {
  if (send.disabled) return;
  const currentChat = chatId;
  send.disabled = true;
  document.querySelectorAll(".suggestions").forEach((row) => row.remove());
  addMessage(question, "user");
  const pending = addMessage("Typing…", "bot pending");

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: question, context }),
    });
    const data = await response.json();
    if (currentChat !== chatId) return;
    if (!response.ok) throw new Error(data.error);
    pending.remove();
    addMessage(data.answer, "bot");
    addSuggestions(data.suggestions);
    if (Object.keys(data.context).length) context = data.context;
  } catch {
    if (currentChat !== chatId) return;
    pending.remove();
    addMessage("I couldn't reach the server. Please try again.", "bot error");
  } finally {
    if (currentChat === chatId) {
      send.disabled = false;
      input.focus();
    }
  }
}

function startChat() {
  chatId += 1;
  context = {};
  send.disabled = false;
  messages.replaceChildren();
  addMessage(`Hello! What would you like to know about ${window.UNIVERSITY}?`, "bot");
  addSuggestions(STARTERS);
  input.focus();
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const question = input.value.trim();
  if (!question || send.disabled) return;
  input.value = "";
  ask(question);
});
document.getElementById("clear").addEventListener("click", startChat);
startChat();
