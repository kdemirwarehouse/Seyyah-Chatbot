import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Header } from "@/components/Header";
import "./globals.css";

export const metadata: Metadata = {
  title: "Seyyah – Türkiye seyahat asistanı",
  description:
    "İstanbul, Antalya ve Elazığ için Kültür Portalı kaynaklı, atıflı seyahat asistanı: gezilecek yerler, yemekler, hediyelikler ve gün gün gezi planı.",
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#faf6ef" },
    { media: "(prefers-color-scheme: dark)", color: "#14181d" },
  ],
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="tr">
      <body>
        <Header />
        <main className="page">{children}</main>
        <footer className="site-footer">
          İçerik <a href="https://www.kulturportali.gov.tr/" target="_blank" rel="noopener noreferrer">T.C. Kültür ve Turizm Bakanlığı Türkiye Kültür Portalı</a>{" "}
          kaynaklarından derlenmiştir. Her yanıtta kaynak bağlantısı verilir; güncel bilgi için kaynağı doğrulayın.
        </footer>
      </body>
    </html>
  );
}
