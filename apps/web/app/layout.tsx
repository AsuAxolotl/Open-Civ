import "./globals.css";
import { Navigation } from "../components/navigation";

export const metadata = { title: "Open Civic", description: "Source-grounded public civic records" };

export default function Layout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body><Navigation /><main className="mx-auto max-w-6xl px-5 py-10">{children}</main></body></html>;
}
