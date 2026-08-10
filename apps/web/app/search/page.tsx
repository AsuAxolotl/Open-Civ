"use client";
import { useState } from "react";
export default function Page() { const [query, setQuery] = useState(""); return <section><h1 className="text-3xl font-bold">Search records</h1><input className="mt-5 w-full rounded border p-3" value={query} onChange={event => setQuery(event.target.value)} placeholder="Search records" /><p className="mt-4 text-slate-600">{query ? "Search indexing is being prepared; browse the public record sections above in the meantime." : "Search will become available when the public search index is enabled."}</p></section>; }
