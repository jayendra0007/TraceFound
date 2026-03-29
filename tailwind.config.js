/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './frontend/templates/**/*.html',
    './frontend/static/js/**/*.js',
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        'primary': 'rgb(var(--tf-primary, 10 102 194) / <alpha-value>)',
        'background-light': 'rgb(var(--tf-background-light, 245 247 248) / <alpha-value>)',
        'background-dark': 'rgb(var(--tf-background-dark, 16 25 34) / <alpha-value>)',
        'navy-custom': 'rgb(var(--tf-navy-custom, 17 20 24) / <alpha-value>)',
        'slate-card': 'rgb(var(--tf-slate-card, 15 23 42) / <alpha-value>)',
        'slate-border': 'rgb(var(--tf-slate-border, 34 47 73) / <alpha-value>)',
        'text-muted': 'rgb(var(--tf-text-muted, 203 213 225) / <alpha-value>)',
      },
      fontFamily: {
        'display': ['var(--tf-font-display, Inter)', 'system-ui', 'sans-serif'],
        'body': ['var(--tf-font-body, Inter)', 'system-ui', 'sans-serif'],
      },
      borderRadius: {
        'DEFAULT': '0.5rem',
        'lg': '1rem',
        'xl': '1.5rem',
        'full': '9999px',
      },
    },
  },
  plugins: [
    require('@tailwindcss/forms'),
    require('@tailwindcss/container-queries'),
  ],
}
