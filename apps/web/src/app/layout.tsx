import type { Metadata } from "next";
import { Inter, Noto_Sans_Bengali, Noto_Sans_Chakma } from "next/font/google";
import { QueryProvider } from "@/components/providers/QueryProvider";
import { Toaster } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

const notoBengali = Noto_Sans_Bengali({
  subsets: ["bengali", "latin"],
  variable: "--font-bengali",
});

const notoChakma = Noto_Sans_Chakma({
  weight: "400",
  subsets: ["chakma", "latin"],
  variable: "--font-chakma",
});

export const metadata: Metadata = {
  title: "Chakma AI",
  description: "Chat naturally in Chakma, Bangla, Romanized, or English.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`dark ${inter.variable} ${notoBengali.variable} ${notoChakma.variable} h-full antialiased`}
    >
      <body className="h-full overflow-hidden bg-background text-foreground">
        <QueryProvider>
          <TooltipProvider>
            {children}
            <Toaster />
          </TooltipProvider>
        </QueryProvider>
      </body>
    </html>
  );
}
