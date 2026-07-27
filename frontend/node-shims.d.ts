declare module 'node:url' {
  export function fileURLToPath(url: URL): string
  export class URL {
    constructor(input: string, base?: string | URL)
  }
}
