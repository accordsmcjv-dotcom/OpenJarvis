import { apiFetch } from './api';

export interface DocumentTemplate {
  id: string;
  label: string;
  sections: string[];
}

export interface CreatorDocument {
  id: string;
  title: string;
  template: string;
  format: 'markdown' | 'text';
  content: string;
  created_at: string;
  updated_at: string;
}

async function readJson<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const detail = await response.text().catch(() => response.statusText);
    throw new Error(detail || `Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export async function fetchDocumentTemplates(): Promise<DocumentTemplate[]> {
  const data = await readJson<{ items: DocumentTemplate[] }>(
    await apiFetch('/v1/document-creator/templates'),
  );
  return data.items;
}

export async function fetchDocuments(query = ''): Promise<CreatorDocument[]> {
  const params = new URLSearchParams();
  if (query.trim()) params.set('q', query.trim());
  const data = await readJson<{ items: CreatorDocument[] }>(
    await apiFetch(`/v1/document-creator/documents?${params.toString()}`),
  );
  return data.items;
}

export async function saveDocument(
  input: Pick<CreatorDocument, 'title' | 'template' | 'format' | 'content'>,
  id?: string,
): Promise<CreatorDocument> {
  const response = await apiFetch(
    id ? `/v1/document-creator/documents/${encodeURIComponent(id)}` : '/v1/document-creator/documents',
    {
      method: id ? 'PUT' : 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(input),
    },
  );
  const data = await readJson<{ item: CreatorDocument }>(response);
  return data.item;
}

export async function deleteDocument(id: string): Promise<void> {
  await readJson(await apiFetch(`/v1/document-creator/documents/${encodeURIComponent(id)}`, { method: 'DELETE' }));
}

export async function exportDocument(id: string): Promise<{ filename: string; media_type: string; content: string }> {
  return readJson(
    await apiFetch(`/v1/document-creator/documents/${encodeURIComponent(id)}/export`),
  );
}

export async function exportDocumentDocx(id: string): Promise<Blob> {
  const response = await apiFetch(
    `/v1/document-creator/documents/${encodeURIComponent(id)}/export/docx`,
  );
  if (!response.ok) {
    const detail = await response.text().catch(() => response.statusText);
    throw new Error(detail || `DOCX export failed: ${response.status}`);
  }
  return response.blob();
}

export async function generateDocument(input: {
  title: string;
  template: string;
  instructions: string;
}): Promise<{ title: string; template: string; content: string }> {
  return readJson(
    await apiFetch('/v1/document-creator/generate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(input),
    }),
  );
}
