module.exports = {
  content: ["./src/**/*.{js,jsx}", "./public/index.html"],
  theme: {
    extend: {
      colors: {
        paper: "#F6F4FA",
        ink: { DEFAULT: "#17142B", soft: "#4A4663", faint: "#8A86A3" },
        marigold: { DEFAULT: "#FFB800", deep: "#B37F00", wash: "#FFF4D1" },
        rani: { DEFAULT: "#D81B60", wash: "#FCE4EC" },
        mehendi: { DEFAULT: "#1F5F4A", wash: "#DDEFE7" },
        line: "#DDD8EC",
      },
      fontFamily: {
        display: ['"Bricolage Grotesque"', "system-ui", "sans-serif"],
        sans: ['"Instrument Sans"', "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
