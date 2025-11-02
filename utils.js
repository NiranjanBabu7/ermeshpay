// frontend/src/utils.js

const API_URL = "http://127.0.0.1:8000"; // your FastAPI backend

export async function createUser(username) {
  const response = await fetch(`${API_URL}/create_user`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, initial_balance: 1000 })
  });
  return response.json();
}

export async function getBalance(username) {
  const response = await fetch(`${API_URL}/balance/${username}`);
  return response.json();
}

export async function makeTransaction(sender, receiver, amount) {
  const response = await fetch(`${API_URL}/transaction`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ sender, receiver, amount })
  });
  return response.json();
}
