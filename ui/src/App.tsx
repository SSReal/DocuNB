import React, { useState } from "react";
import NotebookList from "./components/NotebookList";
import NotebookView from "./components/NotebookView";
import ChatPane from "./components/ChatPane";

export default function App() {
    const [selectedNotebook, setSelectedNotebook] = useState<string | null>(null);

    return (
        <div className="container">
            <div className="left">
                <NotebookList onSelect={setSelectedNotebook} />
            </div>
            <div className="center">
                {selectedNotebook ? (
                    <NotebookView notebookId={selectedNotebook} />
                ) : (
                    <div className="placeholder">Select or create a notebook</div>
                )}
            </div>
            <div className="right">
                <ChatPane notebookId={selectedNotebook} />
            </div>
        </div>
    );
}
