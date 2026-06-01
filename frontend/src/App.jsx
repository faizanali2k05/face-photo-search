import { useEffect, useState } from "react";
import hero from "./assets/hero.png";
import "./App.css";

function App() {
  const [files, setFiles] = useState([]);
  const [photos, setPhotos] = useState([]);
  const [people, setPeople] = useState([]);
  const [loading, setLoading] = useState(false);
  const [renamingId, setRenamingId] = useState(null);
  const [query, setQuery] = useState("");

  const fetchPhotos = async () => {
    const res = await fetch("http://127.0.0.1:8000/photos");
    const data = await res.json();
    setPhotos(data);
  };

  const fetchPeople = async () => {
    const res = await fetch("http://127.0.0.1:8000/people");
    const data = await res.json();
    setPeople(data);
  };

  const refreshAll = async () => {
    await fetchPhotos();
    await fetchPeople();
  };

  const uploadBulk = async () => {
    if (files.length === 0) {
      alert("Please select images or a folder first");
      return;
    }

    setLoading(true);

    const formData = new FormData();

    for (const file of files) {
      formData.append("files", file);
    }

    await fetch("http://127.0.0.1:8000/upload-bulk", {
      method: "POST",
      body: formData,
    });

    setFiles([]);
    await refreshAll();
    setLoading(false);
  };

  const renamePerson = async (personId, currentName) => {
    const newName = prompt("Enter new folder/person name", currentName || "");

    if (!newName) return;

    try {
      setRenamingId(personId);

      let res = await fetch(`http://127.0.0.1:8000/people/${personId}/rename`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ name: newName }),
      });

      // if server doesn't accept PUT, try POST as a fallback
      if (res.status === 405) {
        res = await fetch(`http://127.0.0.1:8000/people/${personId}/rename`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ name: newName }),
        });
      }

      const data = await (async () => {
        try { return await res.json(); } catch { return {}; }
      })();

      if (!res.ok || data.error) {
        const msg = data.error || `Rename failed (status ${res.status})`;
        alert(msg);
      } else {
        await refreshAll();
      }
    } catch (err) {
      alert("Network error while renaming: " + err.message);
    } finally {
      setRenamingId(null);
    }
  };

  useEffect(() => {
    refreshAll();
  }, []);

  const filteredPeople = people.filter((p) =>
    p.name.toLowerCase().includes(query.trim().toLowerCase())
  );

  const filteredPhotos = photos.filter((photo) => {
    if (!query.trim()) return true;
    const q = query.trim().toLowerCase();
    if (photo.filename && photo.filename.toLowerCase().includes(q)) return true;
    if (photo.faces && photo.faces.some((f) => f.person_name?.toLowerCase().includes(q))) return true;
    return false;
  });

  return (
    <div className="container">
      <header className="header">
        <div className="title">
          <h1>Face Photo Search</h1>
          <p className="subtitle">Local face grouping & search — fast, private</p>
        </div>

        <div className="hero">
          <img src={hero} alt="hero" className="hero-image" />
        </div>

        <div className="actions">
          <div className="search">
            <input
              placeholder="Search people or photos..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>

          <button className="btn btn-secondary" onClick={refreshAll}>
            Refresh
          </button>
          <button className="btn btn-primary" onClick={uploadBulk} disabled={loading}>
            {loading ? "Processing..." : `Upload ${files.length} file(s)`}
          </button>
        </div>
      </header>

      <section className="upload-panel">
        <div className="upload-group">
          <label className="file-label">
            <input
              type="file"
              accept="image/*"
              multiple
              onChange={(e) => setFiles(Array.from(e.target.files))}
            />
            <span>Select images</span>
          </label>
          <small className="muted">{files.length} file(s) selected</small>
        </div>

        <div className="upload-group">
          <label className="file-label">
            <input
              type="file"
              accept="image/*"
              multiple
              webkitdirectory="true"
              directory="true"
              onChange={(e) => setFiles(Array.from(e.target.files))}
            />
            <span>Select folder</span>
          </label>
          <small className="muted">Upload a folder of images</small>
        </div>
      </section>

      <main>
        <h2>People</h2>
        {filteredPeople.length === 0 ? (
          <p className="muted">No people detected yet.</p>
        ) : (
          <div className="people-grid">
            {filteredPeople.map((person) => (
              <div key={person.id} className="person-card">
                <div className="avatars">
                  {person.face_urls.slice(0, 4).map((url, index) => (
                    <img key={index} src={url} alt="face" className="avatar" />
                  ))}
                </div>

                <div className="person-meta">
                  <h3>{person.name}</h3>
                  <div className="meta-row">
                    <span className="muted">{person.face_count} faces</span>
                    <button
                      className="btn btn-ghost"
                      onClick={() => renamePerson(person.id, person.name)}
                      disabled={renamingId === person.id}
                    >
                      {renamingId === person.id ? "Renaming..." : "Rename"}
                    </button>
                  </div>
                  <p className="muted">Folder: people/{person.folder_name}</p>
                </div>

                <div className="photo-preview">
                  {person.photo_urls.slice(0, 6).map((url, index) => (
                    <img key={index} src={url} alt="person photo" className="small-photo" />
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}

        <h2>All Uploaded Photos</h2>
        {filteredPhotos.length === 0 ? (
          <p className="muted">No photos uploaded yet.</p>
        ) : (
          <div className="photo-grid">
            {filteredPhotos.map((photo) => (
              <div key={photo.id} className="photo-card">
                <img src={photo.url} alt={photo.filename} className="photo-main" />
                <div className="photo-info">
                  <div className="photo-title">{photo.filename}</div>
                  <div className="muted">{photo.face_count} face(s)</div>
                </div>

                <div className="face-grid">
                  {photo.faces.map((face) => (
                    <div key={face.id} className="face-item">
                      <img src={face.face_url} alt="face" className="face-crop" />
                      <div className="face-name">{face.person_name}</div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}

export default App;