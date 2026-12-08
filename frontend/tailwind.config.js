/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          950: "#070B14",
          900: "#0B0F19",
          800: "#111827",
          700: "#1A2234",
          600: "#243047",
        },
      },
    },
  },
  plugins: [],
};
