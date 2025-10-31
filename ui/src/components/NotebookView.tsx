import React, { useEffect, useState } from "react";
import { getNotebook, getFilesForNotebook, addFilesToNotebook, getChunksForFile } from "../api";

export default function NotebookView({ notebookId }: { notebookId: string }) {
    const [notebook, setNotebook] = useState<any>(null);
    const [files, setFiles] = useState<any[]>([]);
    const [selectedFileChunks, setSelectedFileChunks] = useState<string>("");
    const [newFiles, setNewFiles] = useState<FileList | null>(null);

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
        if (!newFiles || newFiles.length === 0) return;
        const fd = new FormData();
        for (let i = 0; i < newFiles.length; i++) fd.append("files", newFiles[i]);
        await addFilesToNotebook(notebookId, fd);
        await load();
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
                        <input type="file" multiple onChange={(e) => setNewFiles(e.target.files)} />
                        <button type="submit">Add files</button>
                    </form>

                    <h4>Selected file content</h4>
                    <pre className="file-content">{selectedFileChunks || "Click a file to view its content"}</pre>
                </>
            )}
        </div>
    );
}
