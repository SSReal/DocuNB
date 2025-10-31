import axios from "axios";

const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:9999").replace(/\/$/, "");

export async function listNotebooks() {
    return axios.get(`${API_URL}/notebooks`).then((r) => r.data.data || []);
}

export async function createNotebook(form: FormData) {
    return axios.post(`${API_URL}/notebooks`, form, {
        headers: { "Content-Type": "multipart/form-data" },
    }).then((r) => r.data);
}

export async function getNotebook(notebookId: string) {
    return axios.get(`${API_URL}/notebooks/${notebookId}`).then((r) => r.data.data);
}

export async function getFilesForNotebook(notebookId: string) {
    return axios.get(`${API_URL}/notebooks/${notebookId}/files`).then((r) => r.data.data);
}

export async function addFilesToNotebook(notebookId: string, form: FormData) {
    return axios.post(`${API_URL}/notebooks/${notebookId}/files`, form, {
        headers: { "Content-Type": "multipart/form-data" },
    }).then((r) => r.data);
}

export async function getChunksForFile(fileId: string) {
    return axios.get(`${API_URL}/files/${fileId}/chunks`).then((r) => r.data.data || []);
}

export async function postChat(message: any) {
    return axios.post(`${API_URL}/chat`, message).then((r) => r.data);
}

export async function getChatHistory(chatId: string) {
    return axios.get(`${API_URL}/chat/${chatId}`).then((r) => r.data.data || []);
}

export async function listChatsForNotebook(notebookId: string) {
    return axios.get(`${API_URL}/notebooks/${notebookId}/chats`).then((r) => r.data.data || []);
}
