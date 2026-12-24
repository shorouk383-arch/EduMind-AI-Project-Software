/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: { ink: "#17203a", navy: "#142343", mint: "#5dd7c0", lavender: "#9275f8" },
      boxShadow: { card: "0 12px 32px rgba(24, 38, 74, 0.08)" },
    },
  },
  plugins: [],
};
