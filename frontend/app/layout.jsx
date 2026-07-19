import "./globals.css";

export const metadata = {
  title: "Trendi Product Finder",
  description: "Demand capture, marketplace scan, and launch economics in one workspace.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
