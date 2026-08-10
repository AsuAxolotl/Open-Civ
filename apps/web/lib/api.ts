export type Entity = { id: string; entity_type: string; canonical_name: string };
export type Page = { items: Entity[] };
const api = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
export async function getJson<T>(path: string): Promise<T> { const response = await fetch(`${api}${path}`); if (!response.ok) throw new Error(`API request failed: ${response.status}`); return response.json() as Promise<T>; }
