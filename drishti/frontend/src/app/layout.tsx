import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Drishti - Crime Intelligence",
  description: "Conversational crime intelligence for KSP Datathon 2026",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full flex flex-col bg-[#070d14] [background-image:radial-gradient(ellipse_at_top,rgba(34,211,238,0.08),transparent_60%)]">
        {children}
      </body>
    </html>
  );
}
