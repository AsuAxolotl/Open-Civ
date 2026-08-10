"use client";
import { useEffect, useState } from "react";
import { getJson } from "../../lib/api";
type Document = { id: string; canonical_name: string; source_id: string };
export default function Page() { const [items, setItems] = useState<Document[]>([]); useEffect(() => { getJson<Document[]>("/documents").then(setItems).catch(() => undefined); }, []); return <section><h1 className="text-3xl font-bold">Documents</h1><p className="mt-2 text-slate-600">Archived public material and its source records.</p><ul className="mt-6 divide-y rounded-lg border bg-white">{items.map(item => <li key={item.id} className="p-4"><p className="font-medium">{item.canonical_name}</p><a className="text-sm" href={`/provenance/${item.id}`}>View provenance</a></li>)}</ul></section>; }
