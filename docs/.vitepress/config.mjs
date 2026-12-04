import { defineConfig } from 'vitepress'
import { withMermaid } from 'vitepress-plugin-mermaid'
import { readFileSync } from 'fs'
import { resolve, dirname } from 'path'
import { fileURLToPath } from 'url'

const __dirname = dirname(fileURLToPath(import.meta.url))
const initPy = readFileSync(resolve(__dirname, '../../seminary/__init__.py'), 'utf-8')
const appVersion = 'v' + initPy.match(/__version__ = "(.+)"/)[1]

export default withMermaid(defineConfig({
  title: 'SeminaryERP Docs',
  description: 'Documentation for SeminaryERP — a theological seminary management system built on Frappe/ERPNext',

  srcDir: 'en',
  // en/dev/ holds local test pages (e.g. the website widget harness); `vitepress dev` serves them,
  // the published site never does (DOCS_DEV_PAGES=1 keeps them in a local build).
  srcExclude: process.argv.includes('build') && !process.env.DOCS_DEV_PAGES ? ['dev/**'] : [],
  outDir: '.vitepress/dist',

  vite: {
    optimizeDeps: {
      // Pre-bundle all of mermaid. The mermaid plugin pre-bundles only a fixed list of its CommonJS
      // dependencies; mermaid 11.17 added more (fastdom, fastdom-promised…), and served raw they make
      // `vitepress dev` render a blank page ("does not provide an export named 'default'").
      include: ['mermaid'],
    },
  },

  head: [
    ['link', { rel: 'icon', href: '/klisia_icon.png' }],
  ],

  themeConfig: {
    logo: '/klisia_icon.png',

    socialLinks: [
      { icon: 'github', link: 'https://github.com/klisia-org/seminary' },
    ],

    search: {
      provider: 'local',
    },
  },

  locales: {
    root: {
      label: 'English',
      lang: 'en',
      themeConfig: {
        nav: [
          { text: 'Home', link: '/' },
          { text: 'Getting Started', link: '/getting-started/installation' },
          { text: 'Modules', link: '/modules/enrollment' },
          { text: 'Administration', link: '/administration/user-roles' },
          { text: appVersion, link: 'https://github.com/klisia-org/seminary/releases' },
        ],
        sidebar: [
          {
            text: 'Getting Started',
            collapsed: true,
            items: [
              { text: 'Installation', link: '/getting-started/installation' },
              { text: 'Initial Setup', link: '/getting-started/initial-setup' },
              { text: 'Finding Your Way in Desk', link: '/getting-started/finding-your-way' },
              { text: 'Pricing Strategy', link: '/getting-started/pricing-strategy' },
              { text: 'Legacy Grade Import', link: '/getting-started/legacy-grade-import' },
              { text: 'Moving Courses from Another LMS', link: '/getting-started/course-migration' },
              { text: 'Your First Term', link: '/getting-started/first-term' },
              { text: 'Translations', link: '/getting-started/translations' },
            ],
          },
          {
            text: 'Modules',
            collapsed: true,
            items: [
              { text: 'Programs', link: '/modules/program' },
              { text: 'Admissions', link: '/modules/admissions' },
              { text: 'Registration and Term Progress', link: '/modules/registration' },
              { text: 'Degree Audit and Advisors', link: '/modules/degree-audit' },
              { text: 'Student Status, Leave and Holds', link: '/modules/student-status' },
              { text: 'Class Meetings and Recordings', link: '/modules/class-meetings' },
              { text: 'Building a Course', link: '/modules/building-a-course' },
              { text: 'The Gradebook', link: '/modules/gradebook' },
              { text: 'Oral and Video Assessment', link: '/modules/oral-assessment' },
              { text: 'Feedback from Others', link: '/modules/feedback-from-others' },
              { text: 'Competency-Based Education', link: '/modules/competency-based-education' },
              { text: 'Chapel and Formation Attendance', link: '/modules/chapel-and-formation' },
              { text: 'Community', link: '/modules/community' },
              { text: 'People and Student Records', link: '/modules/people-and-records' },
              { text: 'Public Website', link: '/modules/website' },
              { text: 'Enrollment', link: '/modules/enrollment' },
              { text: 'Rooms & Facilities', link: '/modules/rooms' },
              { text: 'Withdrawal', link: '/modules/withdrawal' },
              { text: 'Discipline', link: '/modules/discipline' },
              { text: 'Academic Calendar', link: '/modules/academic-calendar' },
              { text: 'Grading', link: '/modules/grading' },
              { text: 'Attendance', link: '/modules/attendance' },
              { text: 'Graduation Requirements', link: '/modules/graduation-requirements' },
              { text: 'Ordination Tracks', link: '/modules/ordination-tracks' },
              { text: 'Graduation Request', link: '/modules/graduation-request' },
              { text: 'Academic Units & Faculty', link: '/modules/academic-units' },
              { text: 'Course Catalog', link: '/modules/course-catalog' },
              { text: 'Internships', link: '/modules/internship' },
              { text: 'Scholarships', link: '/modules/scholarships' },
              { text: 'Alumni', link: '/modules/alumni' },
              { text: 'Discussions', link: '/modules/discussions' },
              { text: 'Communication', link: '/modules/communication' },
              { text: 'Announcements', link: '/modules/announcements' },
              { text: 'Instructor Payment', link: '/modules/instructor-payment' },
            ],
          },
          {
            text: 'Administration',
            collapsed: true,
            items: [
              { text: 'User Roles', link: '/administration/user-roles' },
              { text: 'Customization', link: '/administration/customization' },
              { text: 'Bible Lookup', link: '/administration/bible-api' },
              { text: 'External Tools (LTI)', link: '/administration/lti-tools' },
            ],
          },
        ],
        editLink: {
          pattern: 'https://github.com/klisia-org/seminary/edit/develop/docs/en/:path',
          text: 'Edit this page on GitHub',
        },
        footer: {
          message: `Released under the GNU Affero General Public License. | ${appVersion}`,
          copyright: 'Copyright © Klisia / SeminaryERP',
        },
      },
    },

    pt: {
      label: 'Português',
      lang: 'pt',
      themeConfig: {
        nav: [
          { text: 'Início', link: '/pt/' },
          { text: 'Primeiros Passos', link: '/pt/getting-started/installation' },
          { text: 'Módulos', link: '/pt/modules/enrollment' },
          { text: 'Administração', link: '/pt/administration/user-roles' },
          { text: appVersion, link: 'https://github.com/klisia-org/seminary/releases' },
        ],
        sidebar: [
          {
            text: 'Primeiros Passos',
            collapsed: true,
            items: [
              { text: 'Instalação', link: '/pt/getting-started/installation' },
              { text: 'Configuração Inicial', link: '/pt/getting-started/initial-setup' },
              { text: 'Estratégia de Preços', link: '/pt/getting-started/pricing-strategy' },
              { text: 'Importação de Notas Antigas', link: '/pt/getting-started/legacy-grade-import' },
              { text: 'Seu Primeiro Período Letivo', link: '/pt/getting-started/first-term' },
              { text: 'Traduções', link: '/pt/getting-started/translations' },
            ],
          },
          {
            text: 'Módulos',
            collapsed: true,
            items: [
              { text: 'Matrícula', link: '/pt/modules/enrollment' },
              { text: 'Trancamento', link: '/pt/modules/withdrawal' },
              { text: 'Calendário Acadêmico', link: '/pt/modules/academic-calendar' },
              { text: 'Avaliação', link: '/pt/modules/grading' },
              { text: 'Requisitos de Formatura', link: '/pt/modules/graduation-requirements' },
              { text: 'Pedido de Formatura', link: '/pt/modules/graduation-request' },
              { text: 'Discussões', link: '/pt/modules/discussions' },
              { text: 'Avisos', link: '/pt/modules/announcements' },
              { text: 'Pagamento de Professores', link: '/pt/modules/instructor-payment' },
            ],
          },
          {
            text: 'Administração',
            collapsed: true,
            items: [
              { text: 'Funções de Usuário', link: '/pt/administration/user-roles' },
              { text: 'Personalização', link: '/pt/administration/customization' },
            ],
          },
        ],
        editLink: {
          pattern: 'https://github.com/klisia-org/seminary/edit/develop/docs/en/:path',
          text: 'Editar esta página no GitHub',
        },
        footer: {
          message: `Licenciado sob a GNU Affero General Public License. | ${appVersion}`,
          copyright: 'Copyright © Klisia / SeminaryERP',
        },
      },
    },

    es: {
      label: 'Español',
      lang: 'es',
      themeConfig: {
        nav: [
          { text: 'Inicio', link: '/es/' },
          { text: 'Primeros Pasos', link: '/es/getting-started/installation' },
          { text: 'Módulos', link: '/es/modules/enrollment' },
          { text: 'Administración', link: '/es/administration/user-roles' },
          { text: appVersion, link: 'https://github.com/klisia-org/seminary/releases' },
        ],
        sidebar: [
          {
            text: 'Primeros Pasos',
            collapsed: true,
            items: [
              { text: 'Instalación', link: '/es/getting-started/installation' },
              { text: 'Configuración Inicial', link: '/es/getting-started/initial-setup' },
              { text: 'Estrategia de Precios', link: '/es/getting-started/pricing-strategy' },
              { text: 'Importación de Calificaciones Antiguas', link: '/es/getting-started/legacy-grade-import' },
              { text: 'Su Primer Período', link: '/es/getting-started/first-term' },
              { text: 'Traducciones', link: '/es/getting-started/translations' },
            ],
          },
          {
            text: 'Módulos',
            collapsed: true,
            items: [
              { text: 'Inscripción', link: '/es/modules/enrollment' },
              { text: 'Retiro', link: '/es/modules/withdrawal' },
              { text: 'Calendario Académico', link: '/es/modules/academic-calendar' },
              { text: 'Calificaciones', link: '/es/modules/grading' },
              { text: 'Requisitos de Graduación', link: '/es/modules/graduation-requirements' },
              { text: 'Solicitud de Graduación', link: '/es/modules/graduation-request' },
              { text: 'Discusiones', link: '/es/modules/discussions' },
              { text: 'Anuncios', link: '/es/modules/announcements' },
              { text: 'Pago de Profesores', link: '/es/modules/instructor-payment' },
            ],
          },
          {
            text: 'Administración',
            collapsed: true,
            items: [
              { text: 'Roles de Usuario', link: '/es/administration/user-roles' },
              { text: 'Personalización', link: '/es/administration/customization' },
            ],
          },
        ],
        editLink: {
          pattern: 'https://github.com/klisia-org/seminary/edit/develop/docs/en/:path',
          text: 'Editar esta página en GitHub',
        },
        footer: {
          message: `Publicado bajo la Licencia Pública General Affero GNU. | ${appVersion}`,
          copyright: 'Copyright © Klisia / SeminaryERP',
        },
      },
    },
  },
}))
