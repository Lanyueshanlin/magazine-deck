/**
 * Magazine Deck — browser half: a drag-and-drop panel that uploads photos,
 * collects the copy, and calls the Host `deck` command.
 *
 * Registered surfaces:
 *  - conversation.input.left  launcher button in the composer tool row
 *  - shell.overlay            the panel itself (frame-wide floating layer)
 */

window.__ModuleLoader__.load({
  id: 'dsh-magazine-deck',
  factory(require) {
    const React = require('react')
    const h = React.createElement
    const { useEffect, useMemo, useRef, useState } = React

    const THEMES = [
      { id: 'paper', zh: '纸白', en: 'Paper' },
      { id: 'mono', zh: '石墨', en: 'Mono' },
      { id: 'moss', zh: '苔绿', en: 'Moss' },
      { id: 'clay', zh: '陶土', en: 'Clay' },
      { id: 'night', zh: '夜色', en: 'Night' },
    ]

    const STRINGS = {
      zh: {
        launcher: '杂志风 PPT',
        title: '杂志风 PPT',
        subtitle: '拖入图片，写下文案，一次排出一本画册',
        drop: '把图片拖到这里，或点击选择',
        dropHint: '支持 JPG / PNG / WebP / GIF，可多张',
        uploading: '上传中…',
        uploadFailed: '上传失败',
        remove: '移除',
        deckTitle: '标题',
        deckTitleEn: '英文标题',
        kicker: '眉标',
        kickerHint: '如 ARANYA / SPACE & LIGHT',
        copy: '文案',
        copyHint: '用 --- 单独一行分隔章节；每节第一行作为小标题，其余作为正文。',
        copyPlaceholder: '海边\n海把光摊开，建筑只需要安静地站着。\n\n---\n\n纪念物\n纪念性建筑以持久的物质方式存在于城市中。',
        theme: '主题',
        output: '输出文件',
        generate: '一键生成',
        generating: '正在排版…',
        cancel: '关闭',
        copyPath: '复制路径',
        copied: '已复制',
        emptyImages: '先拖入至少一张图片',
        emptyCopy: '补一点文案，或只做图册',
        done: '已生成',
        presented: '已在对话中展示',
        presentFailed: '文件已生成；对话展示失败，可让助手用 present 交付',
        failed: '生成失败',
        needSession: '请先打开一个会话',
      },
      en: {
        launcher: 'Magazine deck',
        title: 'Magazine deck',
        subtitle: 'Drop photos, add copy, get an editorial deck',
        drop: 'Drop images here, or click to choose',
        dropHint: 'JPG / PNG / WebP / GIF, several at once',
        uploading: 'Uploading…',
        uploadFailed: 'Upload failed',
        remove: 'Remove',
        deckTitle: 'Title',
        deckTitleEn: 'English title',
        kicker: 'Kicker',
        kickerHint: 'e.g. ARANYA / SPACE & LIGHT',
        copy: 'Copy',
        copyHint: 'Separate chapters with a line containing ---; the first line of a chapter is its heading.',
        copyPlaceholder: 'By the sea\nThe sea spreads the light; the building only has to stand quietly.\n\n---\n\nMonument\nA monument persists in the city both symbolically and physically.',
        theme: 'Theme',
        output: 'Output file',
        generate: 'Build deck',
        generating: 'Laying out…',
        cancel: 'Close',
        copyPath: 'Copy path',
        copied: 'Copied',
        emptyImages: 'Drop at least one image first',
        emptyCopy: 'Add some copy, or keep it image-only',
        done: 'Built',
        presented: 'shown in the chat',
        presentFailed: 'file ready; chat hand-off failed — ask the assistant to present it',
        failed: 'Failed',
        needSession: 'Open a session first',
      },
    }

    function labels(ctx) {
      let id = 'zh'
      try {
        const snapshot = ctx.locale.getLocale()
        if (snapshot && typeof snapshot.id === 'string') id = snapshot.id
      } catch {
        /* fall back to Chinese labels */
      }
      return STRINGS[id.toLowerCase().startsWith('zh') ? 'zh' : 'en']
    }

    // ------------------------------------------------------------ store --

    const store = {
      open: false,
      sessionId: undefined,
      listeners: new Set(),
      set(patch) {
        Object.assign(store, patch)
        for (const listener of [...store.listeners]) listener()
      },
      subscribe(listener) {
        store.listeners.add(listener)
        return () => store.listeners.delete(listener)
      },
    }

    function useStore() {
      const [, force] = useState(0)
      useEffect(() => store.subscribe(() => force((n) => n + 1)), [])
      return store
    }

    const CSS = `
      .dsm-backdrop{position:fixed;inset:0;z-index:2147483000;display:flex;align-items:center;justify-content:center;
        background:color-mix(in srgb, #000 42%, transparent);padding:24px;pointer-events:auto;}
      .dsm-card{width:min(720px,94vw);max-height:88vh;display:flex;flex-direction:column;overflow:hidden;
        background:var(--dsw-alias-bg-overlay,#fff);color:var(--dsw-alias-label-primary,#111);
        border:1px solid var(--dsw-alias-border-l1,#e5e5e5);border-radius:16px;
        box-shadow:0 24px 60px rgba(0,0,0,.28);font:inherit;}
      .dsm-head{display:flex;align-items:flex-start;justify-content:space-between;gap:16px;padding:20px 22px 10px;}
      .dsm-title{font-size:17px;font-weight:600;letter-spacing:.02em;}
      .dsm-sub{margin-top:4px;font-size:12px;color:var(--dsw-alias-label-secondary,#666);}
      .dsm-close{border:0;background:transparent;color:var(--dsw-alias-label-secondary,#666);font-size:20px;line-height:1;
        cursor:pointer;padding:4px 6px;border-radius:8px;}
      .dsm-close:hover{background:var(--dsw-alias-bg-layer-2,#f2f2f2);}
      .dsm-body{padding:6px 22px 18px;overflow:auto;display:flex;flex-direction:column;gap:16px;}
      .dsm-drop{border:1.5px dashed var(--dsw-alias-border-l2,#cfcfcf);border-radius:12px;padding:22px;text-align:center;
        cursor:pointer;background:var(--dsw-alias-bg-layer-1,#fafafa);transition:border-color .15s,background .15s;}
      .dsm-drop.drag{border-color:var(--dsw-alias-brand-primary,#2f6fed);background:var(--dsw-alias-bg-layer-2,#f2f4f8);}
      .dsm-drop-main{font-size:13px;font-weight:500;}
      .dsm-drop-sub{margin-top:6px;font-size:11px;color:var(--dsw-alias-label-secondary,#888);}
      .dsm-thumbs{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px;}
      .dsm-thumb{position:relative;width:76px;height:76px;border-radius:8px;overflow:hidden;border:1px solid var(--dsw-alias-border-l1,#e5e5e5);}
      .dsm-thumb img{width:100%;height:100%;object-fit:cover;display:block;}
      .dsm-thumb button{position:absolute;top:2px;right:2px;width:18px;height:18px;border:0;border-radius:9px;
        background:rgba(0,0,0,.55);color:#fff;font-size:11px;line-height:18px;text-align:center;cursor:pointer;padding:0;}
      .dsm-thumb .dsm-badge{position:absolute;inset:auto 0 0 0;background:rgba(0,0,0,.55);color:#fff;font-size:9px;
        text-align:center;padding:2px 0;}
      .dsm-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px 14px;}
      .dsm-field{display:flex;flex-direction:column;gap:5px;}
      .dsm-field label{font-size:11px;letter-spacing:.04em;color:var(--dsw-alias-label-secondary,#666);text-transform:uppercase;}
      .dsm-field input,.dsm-field textarea{width:100%;box-sizing:border-box;border:1px solid var(--dsw-alias-border-l1,#ddd);
        border-radius:8px;padding:8px 10px;font:inherit;font-size:13px;background:var(--dsw-alias-bg-base,#fff);
        color:var(--dsw-alias-label-primary,#111);outline:none;}
      .dsm-field input:focus,.dsm-field textarea:focus{border-color:var(--dsw-alias-brand-primary,#2f6fed);}
      .dsm-field textarea{min-height:150px;resize:vertical;line-height:1.65;}
      .dsm-hint{font-size:11px;color:var(--dsw-alias-label-secondary,#8a8a8a);}
      .dsm-themes{display:flex;flex-wrap:wrap;gap:6px;}
      .dsm-chip{border:1px solid var(--dsw-alias-border-l1,#ddd);background:transparent;color:var(--dsw-alias-label-secondary,#555);
        border-radius:999px;padding:5px 12px;font-size:12px;cursor:pointer;}
      .dsm-chip[data-on="true"]{border-color:var(--dsw-alias-brand-primary,#2f6fed);color:var(--dsw-alias-label-primary,#111);
        background:var(--dsw-alias-bg-layer-2,#f1f4fa);}
      .dsm-foot{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 22px 18px;
        border-top:1px solid var(--dsw-alias-border-l1,#eee);}
      .dsm-status{font-size:12px;color:var(--dsw-alias-label-secondary,#666);min-height:16px;}
      .dsm-status.error{color:var(--dsw-alias-state-error-primary,#c02626);}
      .dsm-status.ok{color:var(--dsw-alias-state-success-primary,#1a7f37);}
      .dsm-primary{border:0;border-radius:9px;padding:9px 18px;font:inherit;font-size:13px;font-weight:600;cursor:pointer;
        background:var(--dsw-alias-brand-primary,#2f6fed);color:#fff;}
      .dsm-primary:disabled{opacity:.55;cursor:not-allowed;}
      .dsm-ghost{border:1px solid var(--dsw-alias-border-l1,#ddd);background:transparent;color:var(--dsw-alias-label-secondary,#555);
        border-radius:8px;padding:6px 10px;font-size:12px;cursor:pointer;}
    `

    // --------------------------------------------------------- launcher --

    function Launcher(props) {
      const t = labels(props.ctx)
      const onClick = () => {
        store.set({ open: true, sessionId: props.sessionId })
      }
      return h('button', {
        type: 'button',
        title: t.launcher,
        'aria-label': t.launcher,
        onClick,
        className: 'dsm-launcher',
        style: {
          display: 'inline-flex',
          alignItems: 'center',
          gap: 6,
          border: '1px solid var(--dsw-alias-border-l1)',
          background: 'transparent',
          color: 'var(--dsw-alias-label-secondary)',
          borderRadius: 8,
          padding: '5px 9px',
          fontSize: 12,
          cursor: 'pointer',
          lineHeight: 1,
        },
      }, h('span', { style: { fontSize: 13 } }, '▤'), t.launcher)
    }

    // ------------------------------------------------------------ panel --

    function Panel(props) {
      const ctx = props.ctx
      const t = labels(ctx)
      const state = useStore()
      const [images, setImages] = useState([])
      const [title, setTitle] = useState('')
      const [titleEn, setTitleEn] = useState('')
      const [kicker, setKicker] = useState('')
      const [copyText, setCopyText] = useState('')
      const [theme, setTheme] = useState('paper')
      const [outName, setOutName] = useState('')
      const [busy, setBusy] = useState(false)
      const [status, setStatus] = useState({ kind: 'idle', text: '' })
      const [dragging, setDragging] = useState(false)
      const [copied, setCopied] = useState(false)
      const inputRef = useRef(null)

      useEffect(() => {
        if (!state.open) return undefined
        const onKey = (event) => {
          if (event.key === 'Escape') store.set({ open: false })
        }
        window.addEventListener('keydown', onKey)
        return () => window.removeEventListener('keydown', onKey)
      }, [state.open])

      useEffect(() => {
        if (!state.open) return
        if (!outName) {
          const stamp = new Date().toISOString().slice(0, 16).replace(/[:T]/g, '-')
          setOutName(`out/magazine-deck-${stamp}.pptx`)
        }
      }, [state.open])

      const upload = async (files) => {
        const sessionId = state.sessionId
        if (!sessionId) {
          setStatus({ kind: 'error', text: t.needSession })
          return
        }
        const accepted = files.filter((file) => /^image\/(png|jpeg|webp|gif)$/i.test(file.type))
        if (accepted.length === 0) return
        const pending = accepted.map((file) => ({ file, url: URL.createObjectURL(file), ref: null, failed: false }))
        setImages((current) => [...current, ...pending])
        for (const item of pending) {
          try {
            const service = ctx.get('fileUpload')
            if (!service) throw new Error('file upload service unavailable')
            const result = await service.uploadImage(sessionId, item.file, item.file.type, item.file.name)
            if (!result || result.ok !== true) {
              throw new Error(result && result.error ? result.error.message : 'upload rejected')
            }
            const ref = result.value && result.value.image ? result.value.image : null
            setImages((current) => current.map((entry) => (entry === item ? { ...entry, ref } : entry)))
          } catch (error) {
            setImages((current) => current.map((entry) => (entry === item ? { ...entry, failed: true } : entry)))
            setStatus({ kind: 'error', text: `${t.uploadFailed}: ${error instanceof Error ? error.message : String(error)}` })
          }
        }
      }

      const onDrop = (event) => {
        event.preventDefault()
        setDragging(false)
        void upload([...(event.dataTransfer ? event.dataTransfer.files : [])])
      }

      const removeImage = (index) => {
        setImages((current) => {
          const next = [...current]
          const [removed] = next.splice(index, 1)
          if (removed && removed.url) URL.revokeObjectURL(removed.url)
          return next
        })
      }

      const buildSections = () => {
        const usable = images.filter((image) => image.ref)
        const cover = usable[0]
        const pool = usable.length > 1 ? usable.slice(1) : usable
        const blocks = copyText.split(/^\s*---\s*$/m).map((block) => block.trim()).filter(Boolean)
        let cursor = 0
        const sections = blocks.map((block) => {
          const lines = block.split('\n')
          const heading = (lines.shift() || '').trim()
          const body = lines.join('\n').trim()
          const image = pool[cursor]
          if (image) cursor += 1
          return {
            title: heading || undefined,
            body: body || undefined,
            image,
          }
        })
        if (sections.length === 0) {
          sections.push({ title: title || undefined, image: usable[0] })
          if (usable.length > 0) cursor = Math.min(cursor + 1, pool.length)
        }
        const rest = pool.slice(cursor)
        if (rest.length > 0) sections.push({ title: '图集', images: rest })
        return { cover, sections }
      }

      const generate = async () => {
        const sessionId = state.sessionId
        if (!sessionId) {
          setStatus({ kind: 'error', text: t.needSession })
          return
        }
        if (images.filter((image) => image.ref).length === 0 && !copyText.trim()) {
          setStatus({ kind: 'error', text: t.emptyImages })
          return
        }
        setBusy(true)
        setStatus({ kind: 'idle', text: t.generating })
        try {
          const { cover, sections } = buildSections()
          const payloadSections = sections.map((section) => {
            const list = section.images
              ? section.images.map((image) => ({ ref: image.ref }))
              : section.image
                ? [{ ref: section.image.ref }]
                : []
            const entry = {
              title: section.title || undefined,
              body: section.body || undefined,
              images: list,
            }
            return entry
          })
          const spec = {
            title: title || undefined,
            title_en: titleEn || undefined,
            kicker: kicker || undefined,
            theme,
            cover: cover ? { ref: cover.ref, layout: 'framed' } : { layout: 'plain' },
            sections: payloadSections,
            closing: {
              title: '谢谢观看',
              title_en: 'Thank you for reading',
              note: '由 Magazine Deck 生成，可在 PowerPoint 中继续编辑。',
            },
          }
          const line = `/deck ${JSON.stringify({ out: outName, spec })}`
          const commands = ctx.remote && ctx.remote.commands
          if (!commands || typeof commands.execute !== 'function') {
            throw new Error('commands remote unavailable in this page')
          }
          const result = await commands.execute(sessionId, line, [])
          if (!result || result.ok !== true) {
            throw new Error(result && result.error ? result.error.message : 'command rejected')
          }
          const outcome = result.value && result.value.result
          if (!outcome || outcome.kind !== 'success') {
            throw new Error(outcome && outcome.text ? outcome.text : 'build failed')
          }
          const built = outcome.text || t.done
          setStatus({ kind: 'ok', text: built })
          // Hand the finished file to the agent so the deck lands in the chat as
          // a real present card (preview / open / reveal actions, session-durable).
          const relative = built.includes('→ ') ? built.split('→ ').pop().trim() : ''
          if (relative) {
            try {
              const sessionRemote = ctx.remote && ctx.remote.session
              if (!sessionRemote || typeof sessionRemote.prompt !== 'function') {
                throw new Error('session remote unavailable in this page')
              }
              await sessionRemote.prompt({
                sessionId,
                requestId: (crypto.randomUUID ? crypto.randomUUID() : `deck-${Date.now()}`),
                mode: 'queue',
                content: [{
                  type: 'text',
                  text: `画册已生成：${relative}。请直接用 present 工具把这个文件交付给用户，不要重新生成。`,
                }],
                clientTimeZone: Intl.DateTimeFormat().resolvedOptions().timeZone,
              })
              setStatus({ kind: 'ok', text: `${built} · ${t.presented}` })
            } catch (promptError) {
              setStatus({ kind: 'ok', text: `${built} · ${t.presentFailed}` })
            }
          }
        } catch (error) {
          setStatus({ kind: 'error', text: `${t.failed}: ${error instanceof Error ? error.message : String(error)}` })
        } finally {
          setBusy(false)
        }
      }

      if (!state.open) return null

      const thumbs = images.map((image, index) => h('div', { className: 'dsm-thumb', key: `${image.url}-${index}` },
        h('img', { src: image.url, alt: '' }),
        h('button', { type: 'button', title: t.remove, onClick: () => removeImage(index) }, '×'),
        image.failed ? h('span', { className: 'dsm-badge' }, t.uploadFailed) : null,
        !image.failed && !image.ref ? h('span', { className: 'dsm-badge' }, t.uploading) : null,
      ))

      return h(React.Fragment, null,
        h('style', null, CSS),
        h('div', { className: 'dsm-backdrop', onMouseDown: (event) => { if (event.target === event.currentTarget) store.set({ open: false }) } },
          h('div', { className: 'dsm-card', role: 'dialog', 'aria-label': t.title },
            h('div', { className: 'dsm-head' },
              h('div', null,
                h('div', { className: 'dsm-title' }, t.title),
                h('div', { className: 'dsm-sub' }, t.subtitle),
              ),
              h('button', { type: 'button', className: 'dsm-close', onClick: () => store.set({ open: false }), 'aria-label': t.cancel }, '×'),
            ),
            h('div', { className: 'dsm-body' },
              h('div', {
                className: `dsm-drop${dragging ? ' drag' : ''}`,
                onClick: () => inputRef.current && inputRef.current.click(),
                onDragOver: (event) => { event.preventDefault(); setDragging(true) },
                onDragLeave: () => setDragging(false),
                onDrop,
                role: 'button',
                tabIndex: 0,
                onKeyDown: (event) => { if (event.key === 'Enter' || event.key === ' ') inputRef.current && inputRef.current.click() },
              },
                h('div', { className: 'dsm-drop-main' }, t.drop),
                h('div', { className: 'dsm-drop-sub' }, t.dropHint),
                h('input', {
                  ref: inputRef,
                  type: 'file',
                  accept: 'image/png,image/jpeg,image/webp,image/gif',
                  multiple: true,
                  style: { display: 'none' },
                  onChange: (event) => {
                    void upload([...(event.target.files || [])])
                    event.target.value = ''
                  },
                }),
                thumbs.length > 0 ? h('div', { className: 'dsm-thumbs' }, thumbs) : null,
              ),
              h('div', { className: 'dsm-grid' },
                h('div', { className: 'dsm-field' },
                  h('label', null, t.deckTitle),
                  h('input', { value: title, onChange: (event) => setTitle(event.target.value), placeholder: '安静的建造' }),
                ),
                h('div', { className: 'dsm-field' },
                  h('label', null, t.deckTitleEn),
                  h('input', { value: titleEn, onChange: (event) => setTitleEn(event.target.value), placeholder: 'Building Quietly' }),
                ),
                h('div', { className: 'dsm-field' },
                  h('label', null, t.kicker),
                  h('input', { value: kicker, onChange: (event) => setKicker(event.target.value), placeholder: t.kickerHint }),
                ),
                h('div', { className: 'dsm-field' },
                  h('label', null, t.theme),
                  h('div', { className: 'dsm-themes' }, THEMES.map((item) =>
                    h('button', {
                      type: 'button',
                      key: item.id,
                      className: 'dsm-chip',
                      'data-on': String(theme === item.id),
                      onClick: () => setTheme(item.id),
                    }, `${item.zh} ${item.en}`))),
                ),
              ),
              h('div', { className: 'dsm-field' },
                h('label', null, t.copy),
                h('textarea', {
                  value: copyText,
                  onChange: (event) => setCopyText(event.target.value),
                  placeholder: t.copyPlaceholder,
                }),
                h('div', { className: 'dsm-hint' }, t.copyHint),
              ),
            ),
            h('div', { className: 'dsm-foot' },
              h('div', { style: { flex: '1 1 auto', minWidth: 0 } },
                h('div', { className: `dsm-status ${status.kind === 'error' ? 'error' : status.kind === 'ok' ? 'ok' : ''}`, title: status.text },
                  status.text || h('span', null, outName),
                ),
              ),
              h('input', {
                value: outName,
                onChange: (event) => setOutName(event.target.value),
                'aria-label': t.output,
                style: {
                  width: 220,
                  border: '1px solid var(--dsw-alias-border-l1)',
                  borderRadius: 8,
                  padding: '7px 9px',
                  font: 'inherit',
                  fontSize: 12,
                  background: 'var(--dsw-alias-bg-base)',
                  color: 'var(--dsw-alias-label-primary)',
                },
              }),
              h('button', { type: 'button', className: 'dsm-primary', disabled: busy, onClick: () => { void generate() } },
                busy ? t.generating : t.generate),
            ),
          ),
        ),
      )
    }

    return {
      inject: ['slots', 'remote', 'remote.commands', 'remote.session', 'locale'],
      apply(ctx) {
        ctx.slots.inject('conversation.input.left', () => ctx.slots.register({
          name: 'conversation.input.left',
          id: 'magazine-deck-launcher',
          order: 40,
        }, (props) => h(Launcher, { ...props, ctx })))

        ctx.slots.inject('shell.overlay', () => ctx.slots.register({
          name: 'shell.overlay',
          id: 'magazine-deck-panel',
          order: 20,
        }, () => h(Panel, { ctx })))
      },
    }
  },
})
