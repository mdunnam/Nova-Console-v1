import { useState } from "react";

function App() {
  const [scene, setScene] = useState("nova_pc");
  const [mood, setMood] = useState("chill");
  const [aspect, setAspect] = useState("9:16");
  const [images, setImages] = useState<string[]>([]);
  const [prompt, setPrompt] = useState<string>("");
  const [error, setError] = useState<string | null>(null);

  const handleGenerate = async () => {
    try {
      setError(null);
      console.log("Sending generate request...", { scene, mood, aspect });

      const res = await fetch("http://localhost:9000/generate/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          scene_id: scene,
          mood: mood,
          aspect_ratio: aspect,
          num_images: 4,
        }),
      });

      console.log("Response status:", res.status);

      if (!res.ok) {
        const text = await res.text();
        console.error("Backend error:", text);
        setError(`Backend error (${res.status}): ${text}`);
        return;
      }

      const data = await res.json();
      console.log("Response data:", data);

      setImages(data.images || []);
      setPrompt(data.prompt || "");
    } catch (err) {
      console.error("Generate failed:", err);
      setError("Request failed. Check console for details.");
    }
  };

  return (
    <div style={{ padding: 24, fontFamily: "Arial, sans-serif" }}>
      <h1>Nova Console</h1>

      <div style={{ display: "flex", gap: 20, marginBottom: 20 }}>
        <div>
          <label style={{ fontWeight: "bold" }}>Scene</label>
          <br />
          <select
            value={scene}
            onChange={(e) => setScene(e.target.value)}
            style={{ padding: 8, minWidth: 150 }}
          >
            <option value="nova_pc">Nova at PC</option>
            <option value="nova_and_friend">Nova &amp; Friend</option>
          </select>
        </div>

        <div>
          <label style={{ fontWeight: "bold" }}>Mood</label>
          <br />
          <select
            value={mood}
            onChange={(e) => setMood(e.target.value)}
            style={{ padding: 8, minWidth: 150 }}
          >
            <option value="chill">Chill</option>
            <option value="flirty">Flirty</option>
            <option value="focused">Focused</option>
            <option value="playful">Playful</option>
          </select>
        </div>

        <div>
          <label style={{ fontWeight: "bold" }}>Aspect Ratio</label>
          <br />
          <select
            value={aspect}
            onChange={(e) => setAspect(e.target.value)}
            style={{ padding: 8, minWidth: 120 }}
          >
            <option value="9:16">9:16</option>
            <option value="1:1">1:1</option>
          </select>
        </div>

        <button
          onClick={handleGenerate}
          style={{
            padding: "10px 20px",
            backgroundColor: "#333",
            color: "#fff",
            border: "none",
            borderRadius: 4,
            cursor: "pointer",
            height: 42,
          }}
        >
          Generate
        </button>
      </div>

      {/* Error display */}
      {error && (
        <div
          style={{
            marginBottom: 16,
            padding: 10,
            background: "#ffe6e6",
            borderRadius: 4,
            border: "1px solid #ffaaaa",
            color: "#b30000",
            fontSize: 13,
            maxWidth: 800,
          }}
        >
          <strong>Error:</strong> {error}
        </div>
      )}

      {/* Prompt Display */}
      {prompt && (
        <div
          style={{
            marginBottom: 20,
            padding: 10,
            background: "#f5f5f5",
            borderRadius: 4,
          }}
        >
          <strong>Prompt Used:</strong>
          <div style={{ fontSize: 13, marginTop: 4 }}>{prompt}</div>
        </div>
      )}

      {/* Images */}
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
        {images.map((img, i) => (
          <div
            key={i}
            style={{
              border: "1px solid #ddd",
              padding: 6,
              borderRadius: 4,
              width: 150,
              background: "#fff",
            }}
          >
            <div style={{ fontSize: 12, marginBottom: 4 }}>Image {i + 1}</div>
            <img
              src={`http://localhost:9000${img}`}
              alt={`result-${i}`}
              style={{ width: "100%", borderRadius: 4 }}
            />
          </div>
        ))}
      </div>
    </div>
  );
}

export default App;
