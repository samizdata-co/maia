import json
import shutil
import subprocess
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class GenerationTests(unittest.TestCase):
    @staticmethod
    def copier_default(name: str) -> str:
        # copier.yml is flat YAML; read a default without a YAML dependency.
        lines = (ROOT / 'copier.yml').read_text().splitlines()
        start = lines.index(f'{name}:')
        for line in lines[start + 1:]:
            if line.strip().startswith('default:'):
                return line.split(':', 1)[1].strip().strip('"')
        raise KeyError(name)

    def generate(self, *data: str, slug: str = 'plain-test', check: bool = True):
        temporary = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, temporary)
        args = ['project_name=Generated Test', f'project_slug={slug}', *data]
        result = subprocess.run(
            [
                'uvx', 'copier', 'copy', '--defaults', '--skip-tasks',
                '--vcs-ref', 'HEAD', str(ROOT), str(temporary / 'project'),
                *(item for arg in args for item in ('--data', arg)),
            ],
            capture_output=True,
            text=True,
        )
        if check:
            self.assertEqual(result.returncode, 0, result.stderr)
            return temporary / 'project'
        return result

    def test_plain_project_has_no_node_files(self):
        project = self.generate()
        self.assertFalse((project / 'visuals').exists())
        self.assertFalse((project / 'package.json').exists())

    def test_plain_project_has_no_optional_files(self):
        project = self.generate()
        self.assertEqual(sorted(p.name for p in (project / 'docs').iterdir()), ['.gitkeep', 'story.md'])
        self.assertFalse((project / 'pyproject.toml').exists())
        self.assertFalse(list(project.glob('*.Rproj')))

    def test_project_records_answers(self):
        project = self.generate()
        answers = (project / '.copier-answers.yml').read_text()
        self.assertIn('project_slug: plain-test', answers)
        self.assertIn('_src_path:', answers)

    def test_r_quarto_project(self):
        project = self.generate('language=[R]', 'notebook=Quarto')
        self.assertTrue((project / 'plain-test.Rproj').is_file())
        analysis = (project / 'docs/analysis.qmd').read_text()
        self.assertIn('title: "Analysis: Generated Test"', analysis)
        self.assertIn('library(tidyverse)', analysis)
        self.assertNotIn('import pandas', analysis)
        self.assertFalse((project / 'docs/analysis.ipynb').exists())

    def test_python_jupyter_uv_project(self):
        project = self.generate('language=[Python]', 'notebook=Jupyter', 'virtual_env=uv')
        self.assertIn('name = "plain-test"', (project / 'pyproject.toml').read_text())
        self.assertIn('!uv pip install pandas', (project / 'docs/analysis.ipynb').read_text())
        self.assertFalse(list(project.glob('*.Rproj')))

    def test_observable_project(self):
        project = self.generate('notebook=Observable')
        self.assertTrue((project / 'package.json').is_file())
        self.assertIn('Analysis: Generated Test', (project / 'docs/analysis.onb.html').read_text())

    def test_rendered_text_has_no_template_tags(self):
        project = self.generate('language=[R, Python]', 'notebook=Quarto')
        for name in ('README.md', 'docs/story.md', 'hours.klg', 'LICENSE', 'docs/analysis.qmd'):
            text = (project / name).read_text()
            self.assertNotIn('{{', text, name)
            self.assertNotIn('{%', text, name)

    def test_licence_names_project_and_author(self):
        project = self.generate()
        licence = (project / 'LICENSE').read_text()
        year = date.today().year
        self.assertIn('Generated Test: A short description of the project.', licence)
        self.assertIn(f'Copyright (C) {year}  Nicu Calcea', licence)
        self.assertIn(f'Generated Test  Copyright (C) {year}  Nicu Calcea', licence)
        self.assertNotIn('<name of author>', licence)

    def test_invalid_slug_is_rejected(self):
        result = self.generate(slug='not a slug', check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Use letters, numbers, hyphens and underscores only', result.stderr)

    def test_project_vendors_single_pinned_brand(self):
        project = self.generate()
        extension = project / '_extensions/samizdata-co/samizdata'
        self.assertTrue((extension / '_brand.yml').is_file())
        self.assertTrue((extension / 'assets/logos/mark.svg').is_file())
        self.assertFalse((project / '_brand.yml').exists())
        self.assertIn('version: 0.1.0', (extension / '_extension.yml').read_text())
        quarto = (project / '_quarto.yml').read_text()
        self.assertNotIn('brand: _brand.yml', quarto)
        self.assertTrue((project / 'fonts/SpaceGrotesk-Variable.ttf').is_file())
        self.assertTrue((project / 'fonts/WorkSans-Variable.ttf').is_file())
        self.assertIn('include-in-header: samizdata-pdf.tex', quarto)
        self.assertFalse((project / '_extensions/ziaruldegarda').exists())

    def test_zdg_project_vendors_zdg_brand(self):
        project = self.generate('outlet=zdg')
        extension = project / '_extensions/ziaruldegarda/zdg'
        self.assertTrue((extension / '_brand.yml').is_file())
        self.assertTrue((extension / 'assets/logos/logo.svg').is_file())
        self.assertIn('version: 0.1.0', (extension / '_extension.yml').read_text())
        quarto = (project / '_quarto.yml').read_text()
        self.assertIn('include-in-header: zdg-pdf.tex', quarto)
        self.assertNotIn('samizdata', quarto)
        self.assertTrue((project / 'zdg-pdf.tex').is_file())
        self.assertFalse((project / '_extensions/samizdata-co').exists())
        self.assertFalse((project / 'fonts').exists())
        self.assertFalse((project / 'samizdata-pdf.tex').exists())
        self.assertIn('Ziarul de Gardă report styling', (project / 'README.md').read_text())

    def test_zdg_project_has_the_article_skill(self):
        project = self.generate('outlet=zdg')
        skill = project / '.claude/skills/zdg-article'
        self.assertIn('name: zdg-article', (skill / 'SKILL.md').read_text())
        self.assertTrue((skill / 'scripts/zdg_search.py').is_file())
        # Without mozaic charts, the ZdG skill is the only one.
        self.assertEqual([p.name for p in (project / '.claude/skills').iterdir()], ['zdg-article'])
        story = project / 'docs/check.md'
        story.write_text(
            '---\ntitle: "Titlu"\n---\n\n**Un [șapou](https://www.zdg.md/x/) scurt.**\n\n'
            '<!-- SURSĂ? nu se numără -->\n\n## Cât?\n\nText de 20 de caractere\n\n'
            '::: {.content-hidden when-format="pdf"}\n![](../output/charts/exports/a/zdg-ro/web.png){fig-alt="Alt"}\n:::\n',
        )
        result = subprocess.run(
            ['python3', str(skill / 'scripts/count_chars.py'), str(story), '--json'],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        count = json.loads(result.stdout)
        # "Un șapou scurt." (15) + "Cât?" (4) + "Text de 20 de caractere" (23)
        self.assertEqual(count['characters'], 42)
        self.assertEqual([s['characters'] for s in count['sections']], [15, 27])

    def test_other_outlets_have_no_zdg_skill(self):
        project = self.generate('outlet=samizdata', 'charts=mozaic')
        self.assertFalse((project / '.claude/skills/zdg-article').exists())
        self.assertTrue((project / '.claude/skills/mozaic-chart/SKILL.md').is_file())

    def test_project_without_outlet_has_no_brand(self):
        project = self.generate('outlet=none')
        self.assertEqual([p.name for p in (project / '_extensions').iterdir()], ['maia'])
        self.assertFalse((project / 'fonts').exists())
        self.assertEqual(sorted(p.name for p in project.glob('*.tex')), [])
        quarto = (project / '_quarto.yml').read_text()
        self.assertNotIn('include-in-header', quarto)
        self.assertNotIn('report styling', (project / 'README.md').read_text())

    def test_every_project_spellchecks_in_the_outlet_language(self):
        for outlet, lang in [('samizdata', 'en-GB'), ('zdg', 'ro'), ('none', 'en-GB')]:
            with self.subTest(outlet=outlet):
                project = self.generate(f'outlet={outlet}')
                extension = project / '_extensions/maia/spellcheck'
                self.assertTrue((extension / 'spellcheck.lua').is_file())
                for name in ['en_GB.aff', 'en_GB.dic', 'ro_RO.aff', 'ro_RO.dic']:
                    self.assertTrue((extension / 'dictionaries' / name).is_file())
                self.assertTrue((project / 'WORDLIST').is_file())
                quarto = (project / '_quarto.yml').read_text()
                self.assertIn(f'lang: {lang}\n', quarto)
                self.assertIn('filters:\n  - spellcheck\n', quarto)

    @unittest.skipUnless(shutil.which('quarto') and shutil.which('hunspell'), 'needs quarto and hunspell')
    def test_spellcheck_warns_about_mistakes(self):
        project = self.generate()
        (project / 'WORDLIST').write_text('Iohannis\n')
        (project / 'docs/check.md').write_text(
            '---\ntitle: Check\nformat: html\n---\n\n'
            'We realise the wrold is big, says NATO. `codeword` and Iohannis are fine.\n\n'
            '[Am văzut ştiinţa și stiinta.]{lang=ro}\n'
        )
        result = subprocess.run(
            ['quarto', 'render', 'docs/check.md'], cwd=project, capture_output=True, text=True,
        )
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, output)
        self.assertIn('3 possible spelling mistakes in docs/check.md', output)
        self.assertIn('docs/check.md:6:16  wrold → world', output)
        self.assertIn('ştiinţa → știința', output)
        self.assertIn('stiinta → știința', output)
        for accepted in ['realise', 'NATO', 'codeword', 'Iohannis']:
            self.assertNotIn(f'  {accepted} ', output)

    def test_plain_project_has_no_charts(self):
        project = self.generate()
        self.assertFalse((project / 'charts').exists())
        self.assertFalse((project / '.claude').exists())
        self.assertFalse((project / '.github').exists())

    def test_mozaic_charts_use_the_outlet_theme(self):
        for outlet, export in (('samizdata', 'samizdata'), ('zdg', 'zdg')):
            with self.subTest(outlet=outlet):
                project = self.generate(f'outlet={outlet}', 'charts=mozaic')
                charts = project / 'charts'
                theme = (charts / 'src/lib/theme.ts').read_text()
                self.assertIn(f"export {{ {export} as theme }} from './brands/{outlet}/theme.js';", theme)
                brand = (charts / f'src/lib/brands/{outlet}/theme.ts').read_text()
                self.assertIn(f'export const {export} = extendTheme(', brand)
                self.assertTrue((charts / f'src/lib/brands/{outlet}/logo.ts').is_file())
                self.assertEqual(len(list((charts / 'src/lib/brands').iterdir())), 1)

    def test_mozaic_charts_project(self):
        project = self.generate('outlet=zdg', 'charts=mozaic')
        charts = project / 'charts'
        package = json.loads((charts / 'package.json').read_text())
        self.assertEqual(package['name'], 'plain-test-charts')
        # Always the newest mozaic: no version to bump in the template after each mozaic release,
        # and no waiting for pnpm's minimum release age.
        self.assertEqual(package['dependencies']['@samizdata/mozaic'], 'latest')
        self.assertIn("- '@samizdata/mozaic'", (charts / 'pnpm-workspace.yaml').read_text())
        # The mozaic command ships with @samizdata/mozaic (since 0.7.0).
        self.assertNotIn('@samizdata/mozaic-cli', package['devDependencies'])
        self.assertEqual(package['scripts']['export'], 'mozaic export ../output/charts/build --out ../output/charts/exports')
        # Charts build next to the rendered docs, so the whole story publishes from output/.
        self.assertIn("adapter({ pages: '../output/charts/build' })", (charts / 'vite.config.ts').read_text())
        social = (project / '.claude/skills/social-images/scripts/social.ts').read_text()
        self.assertIn("default: '../output/charts/build'", social)
        example = (charts / 'src/charts/example/Chart.svelte').read_text()
        self.assertIn("from '@samizdata/mozaic/frame'", example)
        self.assertNotIn("from 'mozaic/", example)
        config = (charts / 'mozaic.config.ts').read_text()
        self.assertIn("project: 'plain-test'", config)
        self.assertIn("locales: ['ro'] as LocaleCode[]", config)
        # ZdG charts publish to the shared grafice Worker, each project under its slug.
        grafice = self.copier_default('grafice_url')
        self.assertIn(f"baseUrl: '{grafice}plain-test/'", config)
        self.assertEqual(
            package['scripts']['upload'],
            'pnpm build && node "${GRAFICE_DIR:-../../grafice}/scripts/publish.ts" plain-test ../output/charts/build',
        )
        self.assertIn(f'{grafice}plain-test/', (project / 'README.md').read_text())
        self.assertTrue((charts / 'data/example.csv').is_file())
        self.assertTrue((charts / 'src/charts/example/Chart.svelte').is_file())
        self.assertTrue((charts / 'src/routes/embed/[chart]/[locale]/+page.svelte').is_file())
        self.assertIn('{#snippet children(plot)}', (charts / 'AGENTS.md').read_text())
        self.assertTrue((project / '.claude/skills/mozaic-chart/SKILL.md').is_file())
        cover = project / '.claude/skills/cover-image'
        self.assertTrue((cover / 'SKILL.md').is_file())
        self.assertTrue((cover / 'scripts/cover.py').is_file())
        self.assertEqual(len(list((cover / 'assets/examples').glob('*.toml'))), 3)
        social = project / '.claude/skills/social-images'
        self.assertTrue((social / 'SKILL.md').is_file())
        self.assertTrue((social / 'scripts/social.ts').is_file())
        self.assertEqual(package['scripts']['social'], 'node ../.claude/skills/social-images/scripts/social.ts')
        self.assertIn('social: {', config)
        # The skill keeps its files in cover/ and output/cover/, so git must not ignore them.
        self.assertNotIn('cover/', (project / '.gitignore').read_text().splitlines())
        self.assertIn('## Charts', (project / 'README.md').read_text())
        # The root .gitignore must not hide the charts' src/lib.
        self.assertIn('/lib/', (project / '.gitignore').read_text().splitlines())
        # The charts are built locally and hosted anywhere: no GitHub workflow, so commits show no failed runs.
        self.assertFalse((project / '.github').exists())

    def test_mozaic_charts_link_a_local_checkout(self):
        project = self.generate('charts=mozaic', 'mozaic_path=/opt/mozaic')
        package = json.loads((project / 'charts/package.json').read_text())
        self.assertEqual(package['dependencies']['@samizdata/mozaic'], 'link:/opt/mozaic/packages/mozaic')
        self.assertNotIn('@samizdata/mozaic-cli', package['devDependencies'])

    def test_relative_mozaic_path_is_rejected(self):
        result = self.generate('charts=mozaic', 'mozaic_path=../mozaic', check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Use an absolute path', result.stderr)

    def test_mozaic_follows_latest_release(self):
        config = (ROOT / 'copier.yml').read_text()
        self.assertNotIn('mozaic_version', config)
        # Copier's tasks move the lockfile to the newest mozaic on copy and update, unless linked.
        self.assertIn('pnpm --dir charts update @samizdata/mozaic', config)
        self.assertIn("charts == 'mozaic' and not mozaic_path", config)

    def test_mozaic_charts_without_outlet_use_base(self):
        project = self.generate('outlet=none', 'charts=mozaic', 'chart_locales=en,ro')
        charts = project / 'charts'
        theme = (charts / 'src/lib/theme.ts').read_text()
        self.assertIn("extendTheme({ name: 'plain-test', label: 'Generated Test' })", theme)
        self.assertFalse((charts / 'src/lib/brands').exists())
        config = (charts / 'mozaic.config.ts').read_text()
        self.assertIn("locales: ['en', 'ro']", config)
        # Only ZdG charts go to the grafice Worker.
        self.assertIn("baseUrl: ''", config)
        self.assertNotIn('upload', json.loads((charts / 'package.json').read_text())['scripts'])

    def test_invalid_chart_locale_is_rejected(self):
        result = self.generate('charts=mozaic', 'chart_locales=en,fr', check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Use en, ro and ru', result.stderr)

    def test_update_from_v2_keeps_notebooks_in_docs(self):
        temporary = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, temporary)
        template, project = temporary / 'template', temporary / 'project'
        git = lambda *args, cwd: subprocess.run(
            ['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *args],
            cwd=cwd, check=True, capture_output=True,
        )
        # A clone with HEAD tagged as a far-future release, so the v3.0.0 migration runs.
        git('clone', '-q', str(ROOT), str(template), cwd=temporary)
        git('tag', 'v99.0.0', cwd=template)
        copier = ['uvx', 'copier']
        flags = ['--quiet', '--trust', '--defaults', '--skip-tasks']
        subprocess.run(
            [*copier, 'copy', *flags, '--vcs-ref', 'v2.0.0', '--data', 'notebook=Quarto',
             '--data', 'project_slug=update-test', str(template), str(project)],
            check=True, capture_output=True,
        )
        git('init', '-q', cwd=project)
        with open(project / 'notebooks/analysis.qmd', 'a') as file:
            file.write('my analysis\n')
        (project / 'notebooks/extra.qmd').write_text('extra\n')
        git('add', '-A', cwd=project)
        git('commit', '-qm', 'init', cwd=project)
        result = subprocess.run([*copier, 'update', *flags], cwd=project, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((project / 'notebooks').exists())
        self.assertFalse((project / 'story.md').exists())
        self.assertIn('my analysis', (project / 'docs/analysis.qmd').read_text())
        self.assertEqual((project / 'docs/extra.qmd').read_text(), 'extra\n')
        self.assertTrue((project / 'docs/story.md').is_file())

    def test_vendored_mozaic_themes_match_brands(self):
        brands = {
            'samizdata': ROOT.parent / 'samizdata/brand/datavis/mozaic',
            'zdg': ROOT.parent / 'ziaruldegarda/brand/datavis/mozaic',
        }
        for outlet, source in brands.items():
            if not source.is_dir():
                continue
            vendored = next((ROOT / 'template').glob(f"*charts*/src/lib/*brands*/*'{outlet}'*"))
            for file in ('theme.ts', 'logo.ts'):
                with self.subTest(outlet=outlet, file=file):
                    self.assertEqual((vendored / file).read_text(), (source / file).read_text())


if __name__ == '__main__':
    unittest.main()
