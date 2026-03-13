import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}"
  ],
  theme: {
    extend: {
      colors: {
        ink: "#14213d",
        sand: "#f7f3e9",
        ember: "#f77f00",
        moss: "#4a7c59",
        mist: "#d9e2ec"
      },
      fontFamily: {
        sans: ["'Space Grotesk'", "sans-serif"]
      },
      boxShadow: {
        card: "0 20px 50px rgba(20, 33, 61, 0.12)"
      }
    }
  },
  plugins: []
};

export default config;

