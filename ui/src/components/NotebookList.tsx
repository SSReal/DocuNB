import React, { useEffect, useRef, useState } from "react";
import { listNotebooks, createNotebook } from "../api";

export default function NotebookList({ onSelect }: { onSelect: (id: string | null) => void }) {
    const [notebooks, setNotebooks] = useState<any[]>([]);
    const [title, setTitle] = useState("");
    const [description, setDescription] = useState("");
    const [files, setFiles] = useState<FileList | null>(null);
    const fileInputRef = useRef<HTMLInputElement | null>(null);
    const [links, setLinks] = useState<string[]>([]);
    const [newLink, setNewLink] = useState("");

    useEffect(() => {
        refresh();
    }, []);

    async function refresh() {
        const data = await listNotebooks();
        setNotebooks(data || []);
    }

    async function submit(e: React.FormEvent) {
        e.preventDefault();
        const fd = new FormData();
        fd.append("title", title);
        fd.append("description", description);

        // append files if present (files are optional)
        if (files && files.length > 0) {
            for (let i = 0; i < files.length; i++) fd.append("files", files[i]);
        }

        // append links (multiple entries allowed)
        for (const l of links) {
            fd.append("links", l);
        }

        await createNotebook(fd);
        setTitle("");
        setDescription("");
        setFiles(null);
        setLinks([]);
        setNewLink("");
        if (fileInputRef.current) fileInputRef.current.value = "";
        await refresh();
    }

    function addLink() {
        const val = newLink.trim();
        if (!val) return;
        setLinks((s) => [...s, val]);
        setNewLink("");
    }

    function removeLink(idx: number) {
        setLinks((s) => s.filter((_, i) => i !== idx));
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
                <input ref={fileInputRef} type="file" multiple onChange={(e) => setFiles(e.target.files)} />

                <div style={{ marginTop: 8 }}>
                    <label>Links (optional)</label>
                    <div style={{ display: "flex", gap: 8, marginTop: 4 }}>
                        <input placeholder="https://..." value={newLink} onChange={(e) => setNewLink(e.target.value)} />
                        <button type="button" onClick={addLink}>Add</button>
                    </div>
                    <ul className="links-list">
                        {links.map((l, i) => (
                            <li key={i} style={{ display: "flex", alignItems: "center", gap: 8 }}>
                                <a href={l} target="_blank" rel="noreferrer">{l}</a>
                                <button type="button" onClick={() => removeLink(i)}>Remove</button>
                            </li>
                        ))}
                    </ul>
                </div>

                <button type="submit">Create</button>
            </form>
        </div>
    );
}
