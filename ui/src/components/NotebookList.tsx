import React, { useEffect, useState } from "react";
import { listNotebooks, createNotebook } from "../api";

export default function NotebookList({ onSelect }: { onSelect: (id: string | null) => void }) {
    const [notebooks, setNotebooks] = useState<any[]>([]);
    const [title, setTitle] = useState("");
    const [description, setDescription] = useState("");
    const [files, setFiles] = useState<FileList | null>(null);

    useEffect(() => {
        refresh();
    }, []);

    async function refresh() {
        const data = await listNotebooks();
        setNotebooks(data || []);
    }

    async function submit(e: React.FormEvent) {
        e.preventDefault();
        if (!files || files.length === 0) return;
        const fd = new FormData();
        fd.append("title", title);
        fd.append("description", description);
        for (let i = 0; i < files.length; i++) fd.append("files", files[i]);
        await createNotebook(fd);
        setTitle("");
        setDescription("");
        setFiles(null);
        await refresh();
    }

    return (
        <div>
            <h3>Notebooks</h3>
            <ul className="nb-list">
                {notebooks.map((nb: any) => (
                    <li key={nb.id} onClick={() => onSelect(nb.id)}>
                        <strong>{nb.title || "(no title)"}</strong>
                        <div className="muted">{nb.description}</div>
                    </li>
                ))}
            </ul>

            <h4>Create notebook</h4>
            <form onSubmit={submit}>
                <input placeholder="Optional title" value={title} onChange={(e) => setTitle(e.target.value)} />
                <input placeholder="Optional description" value={description} onChange={(e) => setDescription(e.target.value)} />
                <input type="file" multiple onChange={(e) => setFiles(e.target.files)} />
                <button type="submit">Create</button>
            </form>
        </div>
    );
}
