import type { Metadata } from "next";
import { Plus_Jakarta_Sans } from "next/font/google";
import "./globals.css";
import { ViewProvider } from "@/context/ViewContext";
import { LanguageProvider } from "@/context/LanguageContext";
import { ThemeProvider } from "@/context/ThemeContext";
import { CurrencyProvider } from "@/context/CurrencyContext";
import { LayoutContent } from "@/components/LayoutContent";
import { ToastProvider } from "@/context/ToastContext";

const jakarta = Plus_Jakarta_Sans({ subsets: ["latin"], weight: ["400", "500", "600", "700", "800"] });

export const metadata: Metadata = {
  title: "Mango 🥭 | Terminal Financiero Global",
  description: "La plataforma financiera SaaS para el inversor moderno. Análisis institucional, acciones globales, ETFs y mercados internacionales.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="es" suppressHydrationWarning>
      <head>
        <script
          dangerouslySetInnerHTML={{
            __html: `(function(){try{var s=localStorage.getItem("mango_settings");if(s){var t=JSON.parse(s).theme;if(t==="dark"){document.documentElement.classList.add("dark")}else if(t==="mango"){document.documentElement.classList.add("mango")}else if(t==="system"){document.documentElement.classList.add("system-dark")}else if(t==="light"){document.documentElement.classList.remove("dark");document.documentElement.classList.remove("mango");document.documentElement.classList.remove("system-dark")}}else{document.documentElement.classList.add("system-dark")}}catch(e){document.documentElement.classList.add("system-dark")}})()`
          }}
        />
      </head>
      <body className={`${jakarta.className} bg-mango-bg text-mango-primary antialiased`}>
        <ThemeProvider>
          <ToastProvider>
            <LanguageProvider>
              <CurrencyProvider>
                <ViewProvider>
                  <LayoutContent>{children}</LayoutContent>
                </ViewProvider>
              </CurrencyProvider>
            </LanguageProvider>
          </ToastProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
