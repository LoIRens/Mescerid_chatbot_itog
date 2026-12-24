const API_BASE = ""; 
const BOT_AVATAR = "https://cdn-icons-png.flaticon.com/512/4712/4712039.png";
const USER_AVATAR = "https://cdn-icons-png.flaticon.com/512/847/847969.png";


const chatMessages = document.getElementById("chat-messages");
const userInput = document.getElementById("user-input");
const sendButton = document.getElementById("send-button");
const typingIndicator = document.getElementById("typing-indicator");
const clearChatButton = document.getElementById("clear-chat");
const logoutBtn = document.getElementById("logout-btn");

const authModal = document.getElementById("auth-modal");
const authForm = document.getElementById("auth-form");
const modalTitle = document.getElementById("modal-title");
const modalSubmit = document.getElementById("modal-submit");
const modalError = document.getElementById("modal-error");
const switchLink = document.getElementById("switch-link");
const switchText = document.getElementById("switch-text");
const emailGroup = document.getElementById("email-group");


let token = localStorage.getItem("token") || null;
let sessionId = localStorage.getItem("session_id") || null;
let isTyping = false;
let authMode = "login";


function getAuthHeaders() {
    return {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${token}`,
    };
}

function addMessage(text, isUser) {
    const messageElement = document.createElement("div");
    messageElement.classList.add("message", isUser ? "user-message" : "bot-message");
    const formattedText = text.replace(/\n/g, "<br>");
    messageElement.innerHTML = `
        <img src="${isUser ? USER_AVATAR : BOT_AVATAR}" alt="${isUser ? "Пользователь" : "Бот"}" class="message-avatar">
        <div class="message-text">${formattedText}</div>
    `;
    chatMessages.appendChild(messageElement);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function showTyping() {
    isTyping = true;
    userInput.disabled = true;
    sendButton.disabled = true;
    typingIndicator.style.display = "flex";
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function hideTyping() {
    isTyping = false;
    userInput.disabled = false;
    sendButton.disabled = false;
    typingIndicator.style.display = "none";
    userInput.focus();
}

async function apiRequest(url, method, body = null) {
    const opts = {
        method,
        headers: getAuthHeaders(),
    };
    if (body) opts.body = JSON.stringify(body);
    const res = await fetch(url, opts);
    if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err.detail || res.statusText);
    }
    if (res.status === 204) return null;
    return await res.json();
}

function setAuthMode(mode) {
    authMode = mode;
    if (mode === "login") {
        modalTitle.textContent = "Вход в MesceridShop";
        modalSubmit.textContent = "Войти";
        emailGroup.style.display = "none";
        document.getElementById("auth-email").required = false;
        switchText.textContent = "Нет аккаунта?";
        switchLink.textContent = "Зарегистрироваться";
    } else {
        modalTitle.textContent = "Регистрация";
        modalSubmit.textContent = "Зарегистрироваться";
        emailGroup.style.display = "block";
        document.getElementById("auth-email").required = true;
        switchText.textContent = "Уже есть аккаунт?";
        switchLink.textContent = "Войти";
    }
    modalError.textContent = "";
}

switchLink.addEventListener("click", (e) => {
    e.preventDefault();
    setAuthMode(authMode === "login" ? "register" : "login");
});

authForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    modalError.textContent = "";
    const username = document.getElementById("auth-username").value.trim();
    const password = document.getElementById("auth-password").value;
    const email = document.getElementById("auth-email").value.trim();

    try {
        if (authMode === "register") {
            await apiRequest(`${API_BASE}/auth/register`, "POST", {
                username, email, password,
            });
        }
        const data = await apiRequest(`${API_BASE}/auth/login`, "POST", {
            username, password,
        });
        token = data.access_token;
        localStorage.setItem("token", token);
        authModal.classList.add("hidden");
        await initChat();
    } catch (err) {
        modalError.textContent = err.message;
    }
});

logoutBtn.addEventListener("click", () => {
    token = null;
    sessionId = null;
    localStorage.removeItem("token");
    localStorage.removeItem("session_id");
    chatMessages.innerHTML = "";
    authModal.classList.remove("hidden");
    setAuthMode("login");
});

async function createSession() {
    const data = await apiRequest(`${API_BASE}/chat/session`, "POST");
    sessionId = data.session_id;
    localStorage.setItem("session_id", sessionId);
}

async function loadHistory() {
    if (!sessionId) return;
    try {
        const data = await apiRequest(`${API_BASE}/chat/history/${sessionId}`, "GET");
        chatMessages.innerHTML = "";
        for (const msg of data.messages) {
            addMessage(msg.text, msg.sender === "user");
        }
    } catch (err) {
        console.warn("История не загружена:", err.message);
        sessionId = null;
        localStorage.removeItem("session_id");
    }
}

async function sendMessage(text) {
    if (!sessionId) await createSession();
    const data = await apiRequest(`${API_BASE}/chat/message`, "POST", {
        session_id: sessionId,
        text,
    });
    return data.text;
}

async function initChat() {
    if (sessionId) {
        await loadHistory();
    } else {
        addMessage(
            "Привет! Я бот поддержки MesceridShop. Спросите о товарах, доставке или оплате!",
            false
        );
    }
    userInput.disabled = false;
    sendButton.disabled = false;
    userInput.focus();
}

async function handleSendMessage() {
    const userText = userInput.value.trim();
    if (userText === "" || isTyping || !token) return;

    addMessage(userText, true);
    userInput.value = "";
    showTyping();

    try {
        const reply = await sendMessage(userText);
        hideTyping();
        addMessage(reply, false);
    } catch (err) {
        hideTyping();
        addMessage(`⚠ Ошибка: ${err.message}`, false);
    }
}

clearChatButton.addEventListener("click", async () => {
    if (isTyping) hideTyping();
    chatMessages.innerHTML = "";
    sessionId = null;
    localStorage.removeItem("session_id");
    await createSession();
    addMessage(
        "Чат очищен. Чем могу помочь?",
        false
    );
});

sendButton.addEventListener("click", handleSendMessage);
userInput.addEventListener("keypress", (e) => {
    if (e.key === "Enter") handleSendMessage();
});

document.querySelectorAll(".order-btn").forEach(btn => {
    btn.addEventListener("click", () => {
        if (!token) {
            alert("Сначала войдите в аккаунт");
            return;
        }
        const product = btn.dataset.product;
        userInput.value = `Расскажите про ${product}`;
        handleSendMessage();
        document.querySelector(".chat-section").scrollIntoView({ behavior: "smooth" });
    });
});

if (token) {
    authModal.classList.add("hidden");
    initChat();
} else {
    setAuthMode("login");
}