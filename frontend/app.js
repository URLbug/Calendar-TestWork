"use strict";

const state = {
  profile: null,
  habits: [],
  feedback: {},
  selectedDay: localDay(new Date()),
  visibleMonth: new Date().getMonth(),
  visibleYear: new Date().getFullYear(),
  articles: [],
};

const months = ["январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь"];
const monthForms = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"];

function localDay(date) {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
}

function parseLocalDay(day) {
  const [year, month, date] = day.split("-").map(Number);
  return new Date(year, month - 1, date);
}

function formatDay(day) {
  const value = parseLocalDay(day);
  return `${value.getDate()} ${monthForms[value.getMonth()]} ${value.getFullYear()}`;
}

async function request(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
  });
  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error("Сервер вернул неожиданный ответ");
  }
  if (!response.ok) throw new Error(data.error || "Не удалось выполнить запрос");
  return data;
}

let toastTimer;
function notify(message) {
  const toast = document.querySelector("#toast");
  toast.textContent = message;
  toast.classList.add("visible");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("visible"), 3500);
}

function showError(error) {
  console.error(error);
  notify(error.message || "Произошла ошибка");
}

function renderHeader() {
  const today = new Date();
  document.querySelector("#today-number").textContent = today.getDate();
  document.querySelector("#today-month").textContent = `${monthForms[today.getMonth()]} ${today.getFullYear()}`;
  document.querySelector("#header-date").textContent = new Intl.DateTimeFormat("ru-RU", { weekday: "long", day: "numeric", month: "long" }).format(today);
  const name = state.profile?.name || "друг";
  document.querySelector("#today-summary").textContent = `${name}, выберите день в календаре и отметьте свои маленькие победы.`;
}

function renderProfile() {
  const { name, birth_date: birthDate, interests, age, zodiac } = state.profile;
  document.querySelector("#profile-name").value = name;
  document.querySelector("#birth-date").value = birthDate || "";
  document.querySelector("#interests").value = interests.join(", ");
  const facts = document.querySelector("#profile-facts");
  facts.replaceChildren();
  if (age !== null) {
    for (const label of [`Возраст: ${age}`, `Знак: ${zodiac}`]) {
      const chip = document.createElement("span");
      chip.className = "fact";
      chip.textContent = label;
      facts.append(chip);
    }
  }
}

function renderCalendar() {
  document.querySelector("#calendar-month").textContent = `${months[state.visibleMonth]} ${state.visibleYear}`;
  document.querySelector("#selected-day-label").textContent = formatDay(state.selectedDay);
  const grid = document.querySelector("#calendar-days");
  grid.replaceChildren();
  const firstWeekday = (new Date(state.visibleYear, state.visibleMonth, 1).getDay() + 6) % 7;
  const start = new Date(state.visibleYear, state.visibleMonth, 1 - firstWeekday);
  const markedDays = new Set(state.habits.flatMap(habit => habit.completed_days));
  for (let index = 0; index < 42; index += 1) {
    const date = new Date(start.getFullYear(), start.getMonth(), start.getDate() + index);
    const day = localDay(date);
    const button = document.createElement("button");
    button.type = "button";
    button.className = "day";
    if (date.getMonth() !== state.visibleMonth) button.classList.add("outside");
    if (day === localDay(new Date())) button.classList.add("today");
    if (day === state.selectedDay) button.classList.add("selected");
    if (markedDays.has(day)) button.classList.add("has-completion");
    button.dataset.day = day;
    button.setAttribute("aria-label", formatDay(day));
    button.setAttribute("aria-pressed", String(day === state.selectedDay));
    button.textContent = date.getDate();
    grid.append(button);
  }
}

function renderHabits() {
  const list = document.querySelector("#habit-list");
  list.replaceChildren();
  if (!state.habits.length) {
    const empty = document.createElement("p");
    empty.className = "empty-state";
    empty.textContent = "Пока нет привычек. Добавьте первую выше.";
    list.append(empty);
  }
  let doneCount = 0;
  for (const habit of state.habits) {
    const done = habit.completed_days.includes(state.selectedDay);
    if (done) doneCount += 1;
    const row = document.createElement("div");
    row.className = "habit-row";
    const check = document.createElement("button");
    check.type = "button";
    check.className = `habit-check${done ? " done" : ""}`;
    check.dataset.habitId = habit.id;
    check.setAttribute("aria-label", `${done ? "Снять отметку" : "Отметить выполнение"}: ${habit.name}`);
    check.textContent = done ? "✓" : "";
    const name = document.createElement("span");
    name.className = "habit-name";
    name.textContent = habit.name;
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "delete-button";
    remove.dataset.deleteHabit = habit.id;
    remove.setAttribute("aria-label", `Удалить привычку ${habit.name}`);
    remove.textContent = "×";
    row.append(check, name, remove);
    list.append(row);
  }
  document.querySelector("#habit-progress").textContent = `На ${formatDay(state.selectedDay)}: ${doneCount} из ${state.habits.length} привычек выполнено`;
}

async function loadEntertainment() {
  try {
    const day = state.selectedDay;
    const data = await request(`/api/entertainment?day=${encodeURIComponent(day)}`);
    if (day !== state.selectedDay) return;
    document.querySelector("#affirmation-result").textContent = data.affirmation;
    document.querySelector("#horoscope-result").textContent = data.horoscope;
    document.querySelector("#tarot-result").textContent = data.tarot || "Откройте карту, чтобы увидеть результат.";
    document.querySelector("#dice-result").textContent = data.dice ? `Выпало ${data.dice}` : "Бросьте кубик, чтобы увидеть число.";
  } catch (error) {
    showError(error);
  }
}

function renderAdaptation() {
  const ratings = Object.values(state.feedback);
  const positive = ratings.filter(entry => entry.rating === 1).length;
  const negative = ratings.filter(entry => entry.rating === -1).length;
  const interests = state.profile.interests.join(", ") || "общие темы";
  document.querySelector("#adaptation-summary").textContent = `Основа подборки: ${interests}. Оценки: интересно — ${positive}, не интересно — ${negative}. Темы и оценки влияют на порядок карточек.`;
}

function renderNews() {
  const list = document.querySelector("#news-list");
  list.replaceChildren();
  if (!state.articles.length) return;
  for (const article of state.articles) {
    const card = document.createElement("article");
    card.className = "news-card";
    const topic = document.createElement("span");
    topic.className = "news-topic";
    topic.textContent = article.topic;
    const title = document.createElement("h3");
    const link = document.createElement("a");
    link.href = article.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = article.title;
    title.append(link);
    const meta = document.createElement("span");
    meta.className = "news-meta";
    meta.textContent = article.source;
    const reason = document.createElement("span");
    reason.className = "news-reason";
    reason.textContent = `Почему здесь: ${article.reason}`;
    const actions = document.createElement("div");
    actions.className = "feedback-actions";
    for (const [rating, label] of [[1, "＋ Интересно"], [-1, "− Не интересно"]]) {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = label;
      button.dataset.rating = rating;
      button.dataset.url = article.url;
      button.dataset.topic = article.topic;
      if (article.rating === rating) button.classList.add("active");
      actions.append(button);
    }
    card.append(topic, title, meta, reason, actions);
    list.append(card);
  }
}

async function loadNews() {
  const list = document.querySelector("#news-list");
  list.replaceChildren();
  const loading = document.createElement("p");
  loading.className = "muted";
  loading.textContent = "Загружаем реальные новости…";
  list.append(loading);
  try {
    const result = await request("/api/news");
    state.articles = result.articles;
    renderNews();
    if (result.error) {
      const message = document.createElement("p");
      message.className = "empty-state";
      message.textContent = result.error;
      list.append(message);
    }
  } catch (error) {
    list.replaceChildren();
    const message = document.createElement("p");
    message.className = "empty-state";
    message.textContent = error.message;
    list.append(message);
  }
}

async function loadState() {
  const data = await request("/api/state");
  state.profile = data.profile;
  state.habits = data.habits;
  state.feedback = data.feedback;
  renderHeader();
  renderProfile();
  renderCalendar();
  renderHabits();
  renderAdaptation();
  await Promise.all([loadEntertainment(), loadNews()]);
}

document.querySelector("#profile-form").addEventListener("submit", async event => {
  event.preventDefault();
  const form = event.currentTarget;
  const interests = form.elements.namedItem("interests").value.split(",").map(value => value.trim()).filter(Boolean);
  try {
    await request("/api/profile", { method: "PUT", body: JSON.stringify({ name: form.elements.namedItem("name").value, birth_date: form.elements.namedItem("birth_date").value, interests }) });
    notify("Профиль сохранён");
    await loadState();
  } catch (error) { showError(error); }
});

document.querySelector("#habit-form").addEventListener("submit", async event => {
  event.preventDefault();
  const input = document.querySelector("#habit-name");
  try {
    const habit = await request("/api/habits", { method: "POST", body: JSON.stringify({ name: input.value }) });
    state.habits.push(habit);
    input.value = "";
    renderHabits();
    renderCalendar();
  } catch (error) { showError(error); }
});

document.querySelector("#habit-list").addEventListener("click", async event => {
  const check = event.target.closest("[data-habit-id]");
  const remove = event.target.closest("[data-delete-habit]");
  try {
    if (check) {
      const habit = state.habits.find(item => item.id === Number(check.dataset.habitId));
      const completed = !habit.completed_days.includes(state.selectedDay);
      await request(`/api/habits/${habit.id}/completions`, { method: "PUT", body: JSON.stringify({ day: state.selectedDay, completed }) });
      habit.completed_days = completed ? [...habit.completed_days, state.selectedDay] : habit.completed_days.filter(day => day !== state.selectedDay);
    } else if (remove) {
      const id = Number(remove.dataset.deleteHabit);
      if (!window.confirm("Удалить привычку вместе с её историей?")) return;
      await request(`/api/habits/${id}`, { method: "DELETE" });
      state.habits = state.habits.filter(habit => habit.id !== id);
    } else return;
    renderHabits();
    renderCalendar();
  } catch (error) { showError(error); }
});

document.querySelector("#calendar-days").addEventListener("click", event => {
  const button = event.target.closest("[data-day]");
  if (!button) return;
  state.selectedDay = button.dataset.day;
  const date = parseLocalDay(state.selectedDay);
  state.visibleMonth = date.getMonth();
  state.visibleYear = date.getFullYear();
  renderCalendar();
  renderHabits();
  loadEntertainment();
});

function changeMonth(offset) {
  const date = new Date(state.visibleYear, state.visibleMonth + offset, 1);
  state.visibleMonth = date.getMonth();
  state.visibleYear = date.getFullYear();
  renderCalendar();
}
document.querySelector("#previous-month").addEventListener("click", () => changeMonth(-1));
document.querySelector("#next-month").addEventListener("click", () => changeMonth(1));

document.querySelector(".entertainment-grid").addEventListener("click", async event => {
  const button = event.target.closest("[data-draw]");
  if (!button) return;
  try {
    const day = state.selectedDay;
    const kind = button.dataset.draw;
    const data = await request("/api/entertainment", { method: "POST", body: JSON.stringify({ day, kind }) });
    if (day !== state.selectedDay) return;
    document.querySelector(`#${kind}-result`).textContent = kind === "dice" ? `Выпало ${data.result}` : data.result;
  } catch (error) { showError(error); }
});

document.querySelector("#news-list").addEventListener("click", async event => {
  const button = event.target.closest("[data-rating]");
  if (!button) return;
  try {
    const { url, topic } = button.dataset;
    const rating = Number(button.dataset.rating);
    await request("/api/news/feedback", { method: "PUT", body: JSON.stringify({ url, topic, rating }) });
    state.feedback[url] = { topic, rating };
    renderAdaptation();
    await loadNews();
  } catch (error) { showError(error); }
});

document.querySelector("#refresh-news").addEventListener("click", loadNews);
document.querySelector("#reset-adaptation").addEventListener("click", async () => {
  try {
    await request("/api/adaptation", { method: "DELETE" });
    state.feedback = {};
    renderAdaptation();
    await loadNews();
    notify("Адаптация сброшена");
  } catch (error) { showError(error); }
});

loadState().catch(showError);
