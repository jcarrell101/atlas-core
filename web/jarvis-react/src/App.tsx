import { useEffect, useState } from "react";
import "./App.css";

const API = "http://192.168.0.149:8000";

type Stats = {
  files: number;
  assets: number;
};

type FileRecord = {
  file_name: string;
  full_path?: string;
  category: string;
  size_bytes: number;
  indexed_at: string;
};

function App() {
  const [stats, setStats] = useState<Stats>({ files: 0, assets: 0 });
  const [recent, setRecent] = useState<FileRecord[]>([]);
  const [results, setResults] = useState<FileRecord[]>([]);
  const [search, setSearch] = useState("");

  async function loadData() {
    const statsRes = await fetch(`${API}/stats`);
    setStats(await statsRes.json());

    const recentRes = await fetch(`${API}/recent-files`);
    setRecent(await recentRes.json());
  }

  async function runSearch(value: string) {
    setSearch(value);

    if (!value.trim()) {
      setResults([]);
      return;
    }

    const res = await fetch(`${API}/search?q=${encodeURIComponent(value)}`);
    setResults(await res.json());
  }

  useEffect(() => {
    loadData();

    const timer = setInterval(loadData, 5000);

    return () => clearInterval(timer);
  }, []);

  return (
    <div className="app">
      <aside className="sidebar">
        <h1>JARVIS</h1>
        <p>Atlas Core Online</p>

        <nav>
          <a>Dashboard</a>
          <a>Search</a>
          <a>Files</a>
          <a>Customers</a>
          <a>Print Shop</a>
          <a>Technology</a>
        </nav>
      </aside>

      <main className="main">
        <header className="topbar">
          <h2>Dashboard</h2>
          <span className="status">Watcher Online</span>
        </header>

        <section className="search">
          <input
            placeholder="Search files, customers, artwork, engineering plans..."
            value={search}
            onChange={(event) => runSearch(event.target.value)}
          />
        </section>

        <section className="cards">
          <Card title="Indexed Files" value={stats.files} />
          <Card title="Assets" value={stats.assets} />
          <Card title="Database" value="Online" />
          <Card title="Indexer" value="Live" />
        </section>

        {results.length > 0 && (
          <section className="panel">
            <h3>Search Results</h3>
            <FileTable files={results} showPath />
          </section>
        )}

        <section className="panel">
          <h3>Recent Files</h3>
          <FileTable files={recent} />
        </section>
      </main>
    </div>
  );
}

function Card({ title, value }: { title: string; value: string | number }) {
  return (
    <div className="card">
      <p>{title}</p>
      <strong>{value}</strong>
    </div>
  );
}

function FileTable({
  files,
  showPath = false,
}: {
  files: FileRecord[];
  showPath?: boolean;
}) {
  return (
    <div className="table">
      <div className="row header">
        <span>File</span>
        <span>Category</span>
        <span>Size</span>
        <span>Indexed</span>
      </div>

      {files.map((file, index) => (
        <div className="row" key={`${file.file_name}-${index}`}>
          <span>
            <strong>{file.file_name}</strong>
            {showPath && file.full_path && (
              <small className="file-path">{file.full_path}</small>
            )}
          </span>
          <span>{file.category}</span>
          <span>{file.size_bytes} bytes</span>
          <span>{new Date(file.indexed_at).toLocaleString()}</span>
        </div>
      ))}
    </div>
  );
}

export default App;