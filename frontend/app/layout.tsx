import type { Metadata } from "next";
import "@fontsource-variable/epilogue";
import "@fontsource-variable/fraunces/opsz.css";
import "./globals.css";
import { MotionProvider } from "@/components/providers/motion-provider";

export const metadata: Metadata = {
  title: "BizMate AI — Smart Business Record-Keeping",
  description:
    "AI-powered financial record-keeping and business assistant for Sri Lankan small businesses.",
};

const THEME_INIT_SCRIPT = `(function(){try{var t=localStorage.getItem('bizmate_theme');var d=t==='dark'||(!t&&window.matchMedia('(prefers-color-scheme: dark)').matches);if(d){document.documentElement.classList.add('dark');}}catch(e){}})();`;

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full antialiased" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body className="flex min-h-full flex-col bg-background font-sans text-foreground">
        <MotionProvider>{children}</MotionProvider>
      </body>
    </html>
  );
}
