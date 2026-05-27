import { useState } from "react";
import { Api, MetadataResult, SourceDetail } from "../lib/api";

const ACCENT: Record<string, string> = {
  bangumi: "#f09199",
  anilist: "#02a9ff",
};

export default function Lookup() {
  const [q, setQ] = useState("");
  const [result, setResult] = useState<MetadataResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function search() {
    const term = q.trim();
    if (!term) return;
    setLoading(true);
    setError("");
    setResult(null);
    try {
      setResult(await Api.metadata(term));
    } catch (e: any) {
      setError(e?.response?.data?.detail ?? e.message ?? "查詢失敗");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ maxWidth: 1200, margin: "0 auto", padding: "32px 24px" }}>
      <header style={{ marginBottom: 32, display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 16 }}>
        <div>
          <h1 style={{ margin: 0, fontSize: 28 }}>📚 漫畫 Metadata 查詢</h1>
          <p style={{ color: "#8b949e", marginTop: 6 }}>
            同時查 Bangumi 與 AniList，所有來源使用相同 schema
          </p>
        </div>
        <a href="#settings" title="設定"
           style={{ fontSize: 22, textDecoration: "none", padding: "6px 10px" }}>⚙️</a>
      </header>

      <div style={{ display: "flex", gap: 10, marginBottom: 24 }}>
        <input
          autoFocus
          value={q}
          onChange={e => setQ(e.target.value)}
          onKeyDown={e => e.key === "Enter" && search()}
          placeholder="例如:出包王女、Monster Musume、進撃の巨人"
          style={{ flex: 1, fontSize: 16, padding: "10px 14px" }}
        />
        <button onClick={search} disabled={loading} style={{ fontSize: 15, padding: "10px 22px" }}>
          {loading ? "查詢中…" : "查詢"}
        </button>
      </div>

      {error && (
        <div style={{ background: "#3d1a1d", border: "1px solid #a40e26", padding: 12, borderRadius: 6, marginBottom: 16 }}>
          ❌ {error}
        </div>
      )}

      {result && (
        <div style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(380px, 1fr))",
          gap: 20,
        }}>
          {result.sources.map((d, i) => (
            <SourceCard key={`${d.source}-${d.id}-${i}`} d={d} />
          ))}
        </div>
      )}

      {!result && !loading && !error && (
        <div style={{ color: "#6e7681", textAlign: "center", marginTop: 80 }}>
          輸入漫畫名稱後按 Enter
        </div>
      )}
    </div>
  );
}

function SourceCard({ d }: { d: SourceDetail }) {
  const accent = ACCENT[d.source] ?? "#8b949e";
  const label = d.source.charAt(0).toUpperCase() + d.source.slice(1);

  if (!d.id) {
    return (
      <div style={{
        background: "#0d1117", border: "1px dashed #30363d", borderRadius: 10,
        padding: 40, textAlign: "center", color: "#6e7681",
      }}>
        {label} 沒有找到結果
      </div>
    );
  }

  const primary = d.title_cn || d.title_native;
  const secondary = d.title_native && d.title_native !== d.title_cn ? d.title_native : "";

  return (
    <div style={{
      background: "#161b22", border: "1px solid #21262d", borderRadius: 10,
      borderTop: `4px solid ${accent}`, padding: 18, overflow: "hidden",
    }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 14, gap: 8 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <h3 style={{ margin: 0, color: accent }}>{label}</h3>
          <span title="模糊比對分數" style={{
            background: "#21262d", color: scoreColor(d.match_score),
            padding: "2px 8px", borderRadius: 10, fontSize: 12, fontWeight: 600,
          }}>
            {d.match_score.toFixed(1)}
          </span>
        </div>
        <a href={d.url} target="_blank" rel="noreferrer" style={{ fontSize: 13 }}>原站連結 →</a>
      </div>

      <div style={{ display: "flex", gap: 16, marginBottom: 16 }}>
        {d.cover && (
          <img src={d.cover} referrerPolicy="no-referrer" alt=""
               style={{ width: 120, height: 170, objectFit: "cover", borderRadius: 6, flexShrink: 0 }} />
        )}
        <div style={{ minWidth: 0 }}>
          <div style={{ fontSize: 18, fontWeight: 700, lineHeight: 1.3, wordBreak: "break-word" }}>
            {primary || "(無標題)"}
          </div>
          {secondary && (
            <div style={{ fontSize: 14, color: "#8b949e", marginTop: 4, wordBreak: "break-word" }}>
              {secondary}
            </div>
          )}
        </div>
      </div>

      <Row label="連載開始" value={d.serialization_start_date} />
      <Row label="單行本首發" value={d.first_volume_date} />
      <Row label="作者" value={d.authors.join("、")} />
      <Row label="作畫" value={d.artists.join("、")} />
      <Row label="出版社" value={d.publisher} />
      <Row label="連載雜誌" value={d.magazine} />
      <Row label="ISBN" value={d.isbn} />
      <Row label="格式" value={d.platform} />
      <Row label="冊數 / 話數" value={fmtVols(d.volumes, d.chapters)} />
      <Row label="連載期間" value={d.status} />
      <Row label="別名" value={d.alt_titles.join("、")} />
      <Row label="評分" value={fmtRating(d.rating)} />

      <Block label="標籤">
        {d.tags.length > 0 ? (
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {d.tags.map((t, i) => (
              <span key={i} style={{
                background: "#21262d", color: "#c9d1d9", padding: "3px 9px",
                borderRadius: 12, fontSize: 12,
              }}>{t}</span>
            ))}
          </div>
        ) : (
          <span style={{ color: "#6e7681" }}>—</span>
        )}
      </Block>

      <Block label="簡介">
        {d.summary ? (
          <p style={{ whiteSpace: "pre-wrap", margin: 0, lineHeight: 1.7, color: "#c9d1d9" }}>
            {d.summary}
          </p>
        ) : (
          <span style={{ color: "#6e7681" }}>—</span>
        )}
      </Block>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string | null | undefined }) {
  const empty = !value;
  return (
    <div style={{ display: "flex", gap: 12, padding: "6px 0", fontSize: 14 }}>
      <span style={{ color: "#8b949e", width: 90, flexShrink: 0 }}>{label}</span>
      <span style={{ color: empty ? "#6e7681" : "#e6edf3" }}>{empty ? "—" : value}</span>
    </div>
  );
}

function fmtRating(r: { score: number | null; rank: number | null; total: number | null }): string {
  if (r?.score == null) return "";
  return (
    `${r.score} / 10` +
    (r.total ? ` · ${r.total} 人` : "") +
    (r.rank ? ` · 排名 #${r.rank}` : "")
  );
}

function Block({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div style={{ marginTop: 14, paddingTop: 14, borderTop: "1px solid #21262d" }}>
      <div style={{ color: "#8b949e", fontSize: 13, marginBottom: 8 }}>{label}</div>
      {children}
    </div>
  );
}

function scoreColor(s: number): string {
  if (s >= 90) return "#3fb950";
  if (s >= 75) return "#d29922";
  return "#f85149";
}

function fmtVols(v: string, c: string): string {
  const parts: string[] = [];
  if (v) parts.push(`${v} 卷`);
  if (c) parts.push(`${c} 話`);
  return parts.join(" · ");
}
