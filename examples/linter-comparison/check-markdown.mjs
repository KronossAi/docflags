import {readFile, realpath, stat} from 'node:fs/promises'
import {isAbsolute, relative, resolve, sep} from 'node:path'
import {fileURLToPath, pathToFileURL} from 'node:url'
import {remark} from 'remark'
import headingIncrement from 'remark-lint-heading-increment'
import recommended from 'remark-preset-lint-recommended'

const root = await realpath(fileURLToPath(new URL('./fixtures/', import.meta.url)))

function isWithinRoot(path) {
  const inside = relative(root, path)
  return inside !== '..' && !inside.startsWith('..' + sep) && !isAbsolute(inside)
}

async function linkProblem(url, origin) {
  // This demonstration checks local files and never contacts a URL.
  if (!url || /^(?:[a-z][a-z0-9+.-]*:|[\\/])/i.test(url) || /[?#]/.test(url)) {
    return 'expected a relative local file link without a query or fragment'
  }
  try {
    const path = fileURLToPath(new URL(url, pathToFileURL(origin)))
    if (!isWithinRoot(path)) return 'target escapes fixtures'
    const target = await realpath(path)
    if (!isWithinRoot(target)) return 'target escapes fixtures'
    if (!(await stat(target)).isFile()) return 'target is not a regular file'
  } catch (error) {
    return error.code === 'ENOENT' ? 'missing local file' : 'invalid or unreadable local target'
  }
}

async function checkLinks(value, file) {
  const nodes = [remark().parse(value)]
  const definitions = new Map()
  const references = []
  const links = new Set()
  const problems = []
  for (const node of nodes) {
    if (node.children) nodes.push(...node.children)
    if (node.type === 'html') problems.push('raw HTML is outside the local Markdown link check')
    if (node.type === 'link' || node.type === 'image') links.add(node.url)
    if (node.type === 'definition' && !definitions.has(node.identifier)) definitions.set(node.identifier, node.url)
    if (node.type === 'linkReference' || node.type === 'imageReference') references.push(node.identifier)
  }
  for (const identifier of references) links.add(definitions.get(identifier))
  for (const url of links) {
    const problem = await linkProblem(url, file)
    if (problem) problems.push(problem)
  }
  return problems
}

const [mode, input, ...extra] = process.argv.slice(2)
if (!['style', 'links'].includes(mode) || !input || extra.length) {
  console.error('Usage: node check-markdown.mjs <style|links> <fixture.md>')
  process.exitCode = 2
} else {
  try {
    const file = await realpath(resolve(input))
    if (!isWithinRoot(file) || !(await stat(file)).isFile()) throw new Error('expected a file within fixtures')
    const value = await readFile(file, 'utf8')
    const problems = mode === 'style'
      ? (await remark().use(recommended).use(headingIncrement).process({path: input, value})).messages
      : await checkLinks(value, file)
    for (const problem of problems) console.error(`${input}: ${problem}`)
    if (problems.length) process.exitCode = 1
  } catch (error) {
    console.error(`${input}: ${error.message}`)
    process.exitCode = 2
  }
}
