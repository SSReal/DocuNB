import React, { useEffect, useState } from "react";
import { postChat, getChatHistory, listChatsForNotebook } from "../api";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export default function ChatPane({ notebookId }: { notebookId: string | null }) {
    const [chatId, setChatId] = useState<string | null>(null);
    const [messages, setMessages] = useState<any[]>([]);
    const [chats, setChats] = useState<any[]>([]);
    const [text, setText] = useState("");

    useEffect(() => {
        setMessages([]);
        setChatId(null);
        setChats([]);
        if (notebookId) refreshChats();
    }, [notebookId]);

    async function refreshChats() {
        if (!notebookId) return;
        try {
            const list = await listChatsForNotebook(notebookId);
            setChats(list || []);
        } catch (e) {
            console.error("failed to load chats", e);
        }
    }

    async function send() {
        if (!notebookId || !text) return;
        const payload = {
            notebook_id: notebookId,
            message_id: "",
            chat_id: chatId || "",
            message_role: "user",
            content: text,
            metadata: {},
        };
        const res = await postChat(payload);
        const assistant = res.response;
        const id = res.chat_id;
        setChatId(id);
        setMessages((m) => [...m, { role: "user", content: text }, { role: "assistant", content: assistant.content }]);
        // refresh the chat list so newly created/updated chats appear
        await refreshChats();
        setText("");
    }

    async function loadHistory() {
        if (!chatId) return;
        const h = await getChatHistory(chatId);
        setMessages(h.map((m: any) => ({ role: m.message_role, content: m.content })));
    }

    useEffect(() => {
        if (chatId) loadHistory();
    }, [chatId]);

    return (
        <div>
            <h3>Chat</h3>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 8 }}>
                <button onClick={() => { setChatId(null); setMessages([]); }}>New Chat</button>
                <select value={chatId || ""} onChange={(e) => setChatId(e.target.value || null)}>
                    <option value="">(select previous chat)</option>
                    {chats.map((c: any) => (
                        <option key={c.chat_id} value={c.chat_id}>{c.chat_id} {c.last_at ? ` - ${new Date(c.last_at).toLocaleString()}` : ''}</option>
                    ))}
                </select>
                <button onClick={() => { if (chatId) loadHistory(); }}>Load</button>
            </div>
            <div className="chat-window">
                {messages.map((m, i) => (
                    <div key={i} className={`msg ${m.role === "assistant" ? "assistant" : "user"}`}>
                        <strong>{m.role}</strong>
                        <div>
                            <ReactMarkdown remarkPlugins={[remarkGfm]}>{String(m.content || "")}</ReactMarkdown>
                        </div>
                    </div>
                ))}
            </div>
            <div className="chat-controls">
                <textarea value={text} onChange={(e) => setText(e.target.value)} placeholder={notebookId ? "Ask about the notebook..." : "Select a notebook first"} />
                <button onClick={send} disabled={!notebookId || !text}>Send</button>
            </div>
        </div>
    );
}
