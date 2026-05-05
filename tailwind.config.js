/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{vue,ts,js,tsx,jsx}"],
  theme: {
    extend: {
      colors: {
        warmbg: "#FBF6EE",
        warmbg2: "#F3EADB",
        bubble: "#95EC69",
        inkgray: "#8a8a8a",
      },
      fontFamily: {
        art: ['"Ma Shan Zheng"', '"KaiTi"', 'serif'],
      },
      animation: {
        fadeout: "fadeout 700ms ease forwards",
        pop: "pop 320ms cubic-bezier(.2,.9,.3,1.4)",
        slideup: "slideup 260ms ease",
      },
      keyframes: {
        fadeout: { "0%": { opacity: 1 }, "100%": { opacity: 0, transform: "translateY(-12px)" } },
        pop: { "0%": { transform: "scale(.6)", opacity: 0 }, "100%": { transform: "scale(1)", opacity: 1 } },
        slideup: { "0%": { transform: "translateY(8px)", opacity: 0 }, "100%": { transform: "translateY(0)", opacity: 1 } },
      },
    },
  },
  plugins: [],
};
