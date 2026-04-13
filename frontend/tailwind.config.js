/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: ["class"],
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // HRM+ brand — Habeo+ color system
        plum: {
          DEFAULT: "#5C0F3A",
          dark:    "#3D0826",
          mid:     "#7A1650",
          light:   "#9B2068",
          50:      "rgba(92,15,58,0.05)",
        },
        brand: {
          orange:       "#E8611A",
          "orange-light": "#F07840",
        },
        // Semantic — maps to brand
        primary:   "#E8611A",
        secondary: "#5C0F3A",
      },
      fontFamily: {
        sans:    ["DM Sans", "system-ui", "sans-serif"],
        display: ["Syne", "system-ui", "sans-serif"],
      },
      borderRadius: {
        lg: "0.75rem",
        xl: "1rem",
        "2xl": "1.25rem",
      },
      boxShadow: {
        card: "0 1px 3px rgba(0,0,0,0.12), 0 1px 2px rgba(0,0,0,0.08)",
        "card-hover": "0 4px 12px rgba(0,0,0,0.15)",
      },
    },
  },
  plugins: [require("tailwindcss-animate")],
};
