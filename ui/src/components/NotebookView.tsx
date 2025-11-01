import React, { useEffect, useRef, useState } from "react";
import { getNotebook, getFilesForNotebook, addFilesToNotebook, getChunksForFile } from "../api";

export default function NotebookView({ notebookId }: { notebookId: string }) {
    const [notebook, setNotebook] = useState<any>(null);
    const [files, setFiles] = useState<any[]>([]);
    const [selectedFileChunks, setSelectedFileChunks] = useState<string>("");
    const [newFiles, setNewFiles] = useState<FileList | null>(null);
    const fileInputRef = useRef<HTMLInputElement | null>(null);
    const [links, setLinks] = useState<string[]>([]);
    const [newLink, setNewLink] = useState("");

    useEffect(() => {
        if (!notebookId) return;
        load();
    }, [notebookId]);

    async function load() {
        const nb = await getNotebook(notebookId);
        setNotebook(nb);
        const f = await getFilesForNotebook(notebookId);
        setFiles(f || []);
        setSelectedFileChunks("");
    }

    async function onAddFiles(e: React.FormEvent) {
        e.preventDefault();
        const fd = new FormData();

        // append files only if present (files are optional for this operation)
        if (newFiles && newFiles.length > 0) {
            for (let i = 0; i < newFiles.length; i++) fd.append("files", newFiles[i]);
        }

        // append any links added by the user
        for (const l of links) {
            fd.append("links", l);
        }

        // If nothing provided, do nothing
        if ((!(newFiles && newFiles.length > 0)) && links.length === 0) return;

        await addFilesToNotebook(notebookId, fd);
        setNewFiles(null);
        setLinks([]);
        setNewLink("");
        if (fileInputRef.current) fileInputRef.current.value = "";
        await load();
    }

    function addLink() {
        const v = newLink.trim();
        if (!v) return;
        setLinks((s) => [...s, v]);
        setNewLink("");
    }

    function removeLink(idx: number) {
        setLinks((s) => s.filter((_, i) => i !== idx));
    }

    async function viewFile(fileId: string) {
        const chunks = await getChunksForFile(fileId);
        setSelectedFileChunks((chunks || []).map((c: any) => c.content).join("\n\n"));
    }

    return (
        <div>
            {notebook && (
                <>
                    <h2>{notebook.title}</h2>
                    <p className="muted">{notebook.description}</p>
                    <h4>Files</h4>
                    <ul className="file-list">
                        {files.map((f: any) => (
                            <li key={f.id}>
                                <button onClick={() => viewFile(f.id)} className="link">{f.filename}</button>
                            </li>
                        ))}
                    </ul>

                    <form onSubmit={onAddFiles}>
                        <input ref={fileInputRef} type="file" multiple onChange={(e) => setNewFiles(e.target.files)} />

                        <div style={{ marginTop: 8 }}>
                            <label>Add links (optional)</label>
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

                        <button type="submit">Add files</button>
                    </form>

                    <h4>Selected file content</h4>
                    <pre className="file-content">{selectedFileChunks || "Click a file to view its content"}</pre>
                </>
            )}
        </div>
    );
}
