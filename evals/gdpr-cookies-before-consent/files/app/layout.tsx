import Script from "next/script";
import CookieBanner from "../components/CookieBanner";

const GA_ID = "G-EXAMPLE0001";
const PIXEL_ID = "000000000000001";

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        {children}
        <CookieBanner />
        <Script src={`https://www.googletagmanager.com/gtag/js?id=${GA_ID}`} strategy="afterInteractive" />
        <Script id="ga-init" strategy="afterInteractive">
          {`window.dataLayer = window.dataLayer || []; function gtag(){dataLayer.push(arguments);} gtag("js", new Date()); gtag("config", "${GA_ID}");`}
        </Script>
        <Script id="meta-pixel" strategy="afterInteractive">
          {`!function(f,b,e,v,n,t,s){/* Meta pixel loader */}(window, document, "script", "https://connect.facebook.net/en_US/fbevents.js"); fbq("init", "${PIXEL_ID}"); fbq("track", "PageView");`}
        </Script>
      </body>
    </html>
  );
}
