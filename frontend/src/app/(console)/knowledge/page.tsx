"use client";

import { FormEvent, useEffect, useState } from "react";
import { useAuth } from "@/lib/auth";
import {
  api,
  type KnowledgeBase,
  type KnowledgeDocument,
  type KnowledgeHit,
  type Project,
} from "@/lib/api";
import { EmptyState, ErrorBanner, LoadingBlock, PageHeader, Panel, StatusBadge } from "@/components/ui";

export default function KnowledgePage() {
  const { token } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState("");
  const [bases, setBases] = useState<KnowledgeBase[]>([]);
  const [kbId, setKbId] = useState("");
  const [docs, setDocs] = useState<KnowledgeDocument[]>([]);
  const [hits, setHits] = useState<KnowledgeHit[]>([]);
  const [query, setQuery] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  async function refreshBases(tok: string, pid?: string) {
    const list = await api.listKnowledgeBases(tok, pid || undefined);
    setBases(list);
    const id = kbId && list.some((b) => b.id === kbId) ? kbId : list[0]?.id || "";
    setKbId(id);
    if (id) setDocs(await api.listKnowledgeDocuments(tok, id));
    else setDocs([]);
  }

  useEffect(() => {
    if (!token) return;
    setLoading(true);
    api
      .listProjects(token)
      .then(async (p) => {
        setProjects(p);
        const pid = p[0]?.id || "";
        setProjectId(pid);
        await refreshBases(token, pid || undefined);
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  useEffect(() => {
    if (!token || !kbId) return;
    api.listKnowledgeDocuments(token, kbId).then(setDocs).catch((e) => setError(e.message));
  }, [token, kbId]);

  if (loading) return <LoadingBlock />;

  return (
    <div className="animate-rise">
      <PageHeader
        title="知识库中心"
        description="创建知识库、上传文档、查看解析状态，并做带来源引用的检索测试。"
      />
      <ErrorBanner message={error} />

      <div className="mb-4 flex flex-wrap gap-2">
        <select
          className="field max-w-[220px]"
          value={projectId}
          onChange={async (e) => {
            const pid = e.target.value;
            setProjectId(pid);
            if (!token) return;
            try {
              await refreshBases(token, pid || undefined);
            } catch (err) {
              setError(err instanceof Error ? err.message : "加载失败");
            }
          }}
        >
          <option value="">组织级</option>
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              项目：{p.name}
            </option>
          ))}
        </select>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Panel>
          <h3 className="text-sm text-[var(--accent)]">知识库</h3>
          <form
            className="mt-3 space-y-2"
            onSubmit={async (e: FormEvent<HTMLFormElement>) => {
              e.preventDefault();
              if (!token) return;
              const form = e.currentTarget;
              const fd = new FormData(form);
              setBusy(true);
              setError(null);
              try {
                await api.createKnowledgeBase(token, {
                  name: String(fd.get("name") || ""),
                  description: String(fd.get("description") || "") || undefined,
                  project_id: projectId || undefined,
                });
                form.reset();
                await refreshBases(token, projectId || undefined);
              } catch (err) {
                setError(err instanceof Error ? err.message : "创建失败");
              } finally {
                setBusy(false);
              }
            }}
          >
            <input name="name" required placeholder="知识库名称" className="field" />
            <input name="description" placeholder="描述（可选）" className="field" />
            <button type="submit" className="btn-primary" disabled={busy}>
              创建知识库
            </button>
          </form>
          <ul className="mt-4 space-y-1">
            {bases.map((b) => (
              <li key={b.id}>
                <button
                  type="button"
                  onClick={() => setKbId(b.id)}
                  className={`w-full rounded-md px-3 py-2 text-left text-sm ${
                    kbId === b.id ? "bg-[var(--accent)]/15 text-[var(--accent)]" : "text-[var(--muted)]"
                  }`}
                >
                  <div className="flex justify-between gap-2">
                    <span>{b.name}</span>
                    <StatusBadge status={b.status} />
                  </div>
                </button>
              </li>
            ))}
            {bases.length === 0 && <EmptyState title="暂无知识库" />}
          </ul>
        </Panel>

        <Panel>
          <h3 className="text-sm text-[var(--accent)]">文档上传</h3>
          <form
            className="mt-3 space-y-2"
            onSubmit={async (e: FormEvent<HTMLFormElement>) => {
              e.preventDefault();
              if (!token || !kbId) return;
              const form = e.currentTarget;
              const fd = new FormData(form);
              setBusy(true);
              setError(null);
              try {
                await api.uploadKnowledgeDocument(token, kbId, {
                  name: String(fd.get("name") || ""),
                  content: String(fd.get("content") || ""),
                });
                form.reset();
                setDocs(await api.listKnowledgeDocuments(token, kbId));
              } catch (err) {
                setError(err instanceof Error ? err.message : "上传失败");
              } finally {
                setBusy(false);
              }
            }}
          >
            <input name="name" required placeholder="文档名称" className="field" disabled={!kbId} />
            <textarea
              name="content"
              required
              rows={5}
              placeholder="粘贴文档正文"
              className="field resize-y"
              disabled={!kbId}
            />
            <button type="submit" className="btn-primary" disabled={busy || !kbId}>
              上传并解析
            </button>
          </form>
          <ul className="mt-4 space-y-2">
            {docs.map((d) => (
              <li key={d.id} className="rounded-md border border-[var(--line)] px-3 py-2 text-sm">
                <div className="flex justify-between gap-2">
                  <span>{d.name}</span>
                  <StatusBadge status={d.parse_status} />
                </div>
                <p className="mt-1 line-clamp-2 text-xs text-[var(--muted)]">{d.content_preview}</p>
              </li>
            ))}
            {docs.length === 0 && <EmptyState title="暂无文档" hint="选择知识库后上传。" />}
          </ul>
        </Panel>
      </div>

      <Panel className="mt-4">
        <h3 className="text-sm text-[var(--accent)]">检索测试（含 citation）</h3>
        <div className="mt-3 flex flex-wrap gap-2">
          <input
            className="field max-w-md"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="例如：差旅报销标准"
          />
          <button
            type="button"
            className="btn-secondary"
            disabled={!token || busy || !query.trim()}
            onClick={async () => {
              if (!token) return;
              setBusy(true);
              setError(null);
              try {
                setHits(
                  await api.retrieveKnowledge(token, {
                    query,
                    knowledge_base_id: kbId || undefined,
                    project_id: projectId || undefined,
                  }),
                );
              } catch (err) {
                setError(err instanceof Error ? err.message : "检索失败");
              } finally {
                setBusy(false);
              }
            }}
          >
            检索
          </button>
        </div>
        <ul className="mt-3 space-y-2">
          {hits.map((h, idx) => (
            <li key={`${h.citation.document_id}-${idx}`} className="rounded-md border border-[var(--line)] px-3 py-2 text-sm">
              <p>{h.content}</p>
              <p className="mt-1 text-xs text-[var(--muted)]">
                来源 {h.citation.document_name} · 分 {h.citation.score.toFixed(2)}
              </p>
            </li>
          ))}
          {hits.length === 0 && <li className="text-sm text-[var(--muted)]">上传文档后发起检索。</li>}
        </ul>
      </Panel>
    </div>
  );
}
