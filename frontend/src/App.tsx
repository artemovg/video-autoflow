import React, { useEffect, useState } from 'react'
import { Upload, Cpu, Scissors, Download, CheckCircle2, Loader2 } from 'lucide-react'

interface ProviderItem {
  id: string
  name: string
  type: string
}

interface JobStatus {
  job_id: string
  status: string
  progress: number
  message: string
  artifacts: { format: string; filename: string }[]
}

const EXPORT_OPTIONS = [
  { id: 'premiere_xml', label: 'Adobe Premiere Pro (.xml)' },
  { id: 'fcpxml', label: 'DaVinci Resolve / Final Cut (.fcpxml)' },
  { id: 'capcut', label: 'CapCut Desktop (draft_content.json)' },
  { id: 'srt', label: 'Субтитры (.srt)' },
  { id: 'mp4', label: 'Готовый рендер (.mp4)' },
]

export default function App() {
  const [file, setFile] = useState<File | null>(null)
  const [sttList, setSttList] = useState<ProviderItem[]>([])
  const [llmList, setLlmList] = useState<ProviderItem[]>([])

  const [removeSilence, setRemoveSilence] = useState(true)
  const [transcribe, setTranscribe] = useState(true)
  const [detectHighlights, setDetectHighlights] = useState(false)
  const [verticalCrop, setVerticalCrop] = useState(false)

  const [sttProvider, setSttProvider] = useState('faster_whisper')
  const [llmProvider, setLlmProvider] = useState('ollama')
  const [llmPrompt, setLlmPrompt] = useState(
    'Выбери самые динамичные фрагменты для Reels/Shorts (до 60 сек) и убери воду.'
  )
  const [exports, setExports] = useState<string[]>(['premiere_xml', 'srt'])

  const [job, setJob] = useState<JobStatus | null>(null)
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    fetch('/api/v1/providers')
      .then((r) => r.json())
      .then((data) => {
        setSttList(data.stt || [])
        setLlmList(data.llm || [])
      })
      .catch(() => {})
  }, [])

  useEffect(() => {
    if (!job || ['COMPLETED', 'FAILED'].includes(job.status)) return
    const timer = setInterval(async () => {
      const res = await fetch(`/api/v1/jobs/${job.job_id}`)
      const data: JobStatus = await res.json()
      setJob(data)
    }, 2000)
    return () => clearInterval(timer)
  }, [job])

  const toggleExport = (id: string) => {
    setExports((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    )
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file || exports.length === 0) return

    setSubmitting(true)
    const formData = new FormData()
    formData.append('file', file)
    formData.append(
      'options_json',
      JSON.stringify({
        remove_silence: removeSilence,
        transcribe,
        detect_highlights: detectHighlights,
        vertical_crop: verticalCrop,
        stt_provider: sttProvider,
        llm_provider: llmProvider,
        llm_prompt: llmPrompt,
        export_formats: exports,
      })
    )

    try {
      const res = await fetch('/api/v1/jobs', { method: 'POST', body: formData })
      const data: JobStatus = await res.json()
      setJob(data)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-6 md:p-10">
      <div className="max-w-4xl mx-auto space-y-8">
        <header className="border-b border-slate-800 pb-5">
          <h1 className="text-3xl font-bold tracking-tight">VideoAutoFlow</h1>
          <p className="text-slate-400 mt-1">
            Загрузите сырой файл, выберите этапы обработки, нейросети и формат выгрузки в монтажку.
          </p>
        </header>

        <form onSubmit={handleSubmit} className="space-y-6">
          {/* 1. Загрузка файла */}
          <section className="bg-slate-900 border border-slate-800 rounded-xl p-6">
            <h2 className="text-lg font-semibold flex items-center gap-2 mb-4">
              <Upload className="w-5 h-5 text-sky-400" /> 1. Исходное видео
            </h2>
            <label className="block border-2 border-dashed border-slate-700 hover:border-sky-500 transition rounded-lg p-8 text-center cursor-pointer">
              <input
                type="file"
                accept="video/*"
                className="hidden"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
              {file ? (
                <div className="text-sky-400 font-medium">
                  Выбран файл: {file.name} ({(file.size / 1024 / 1024).toFixed(1)} МБ)
                </div>
              ) : (
                <div className="text-slate-400">
                  Нажмите, чтобы выбрать видеофайл (.mp4, .mov, .mkv)
                </div>
              )}
            </label>
          </section>

          {/* 2. Действия с видео */}
          <section className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
            <h2 className="text-lg font-semibold flex items-center gap-2">
              <Scissors className="w-5 h-5 text-emerald-400" /> 2. Что сделать с видео
            </h2>
            <div className="grid sm:grid-cols-2 gap-3">
              {[
                ['Вырезать паузы и тишину', removeSilence, setRemoveSilence],
                ['Сделать транскрибацию и субтитры', transcribe, setTranscribe],
                ['Найти лучшие моменты (AI-нарезка)', detectHighlights, setDetectHighlights],
                ['Обрезать под вертикаль 9:16', verticalCrop, setVerticalCrop],
              ].map(([label, val, setter]) => (
                <label
                  key={label as string}
                  className="flex items-center gap-3 bg-slate-950 border border-slate-800 rounded-lg p-3 cursor-pointer"
                >
                  <input
                    type="checkbox"
                    checked={val as boolean}
                    onChange={(e) => (setter as React.Dispatch<React.SetStateAction<boolean>>)(e.target.checked)}
                    className="w-4 h-4 accent-sky-500"
                  />
                  <span className="text-sm">{label as string}</span>
                </label>
              ))}
            </div>

            {detectHighlights && (
              <div>
                <label className="block text-sm text-slate-400 mb-1">Промпт для AI-редактора:</label>
                <textarea
                  rows={2}
                  value={llmPrompt}
                  onChange={(e) => setLlmPrompt(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-3 text-sm"
                />
              </div>
            )}
          </section>

          {/* 3. Выбор нейросетей */}
          <section className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
            <h2 className="text-lg font-semibold flex items-center gap-2">
              <Cpu className="w-5 h-5 text-violet-400" /> 3. Нейросети (локальные и облачные)
            </h2>
            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm text-slate-400 mb-1">Распознавание речи (STT)</label>
                <select
                  value={sttProvider}
                  onChange={(e) => setSttProvider(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-sm"
                >
                  {sttList.length === 0 && <option value="faster_whisper">Faster-Whisper (Локально)</option>}
                  {sttList.map((p) => (
                    <option key={p.id} value={p.id}>{p.name}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm text-slate-400 mb-1">Языковая модель (LLM)</label>
                <select
                  value={llmProvider}
                  onChange={(e) => setLlmProvider(e.target.value)}
                  className="w-full bg-slate-950 border border-slate-800 rounded-lg p-2.5 text-sm"
                >
                  {llmList.length === 0 && <option value="ollama">Ollama (Локально)</option>}
                  {llmList.map((p) => (
                    <option key={p.id} value={p.id}>{p.name}</option>
                  ))}
                </select>
              </div>
            </div>
          </section>

          {/* 4. Выгрузка в монтажные программы */}
          <section className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
            <h2 className="text-lg font-semibold flex items-center gap-2">
              <Download className="w-5 h-5 text-amber-400" /> 4. Куда выгрузить результат
            </h2>
            <div className="grid sm:grid-cols-2 gap-3">
              {EXPORT_OPTIONS.map((opt) => (
                <label
                  key={opt.id}
                  className="flex items-center gap-3 bg-slate-950 border border-slate-800 rounded-lg p-3 cursor-pointer"
                >
                  <input
                    type="checkbox"
                    checked={exports.includes(opt.id)}
                    onChange={() => toggleExport(opt.id)}
                    className="w-4 h-4 accent-amber-500"
                  />
                  <span className="text-sm">{opt.label}</span>
                </label>
              ))}
            </div>
          </section>

          <button
            type="submit"
            disabled={!file || submitting || exports.length === 0}
            className="w-full bg-sky-600 hover:bg-sky-500 disabled:bg-slate-800 disabled:text-slate-500 font-semibold py-3.5 rounded-xl transition"
          >
            {submitting ? 'Отправка файла...' : 'Запустить обработку'}
          </button>
        </form>

        {/* Статус задачи */}
        {job && (
          <section className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 font-semibold">
                {job.status === 'COMPLETED' ? (
                  <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                ) : (
                  <Loader2 className="w-5 h-5 text-sky-400 animate-spin" />
                )}
                <span>Статус: {job.status}</span>
              </div>
              <span className="text-sm text-slate-400">{job.progress}%</span>
            </div>

            <div className="w-full bg-slate-800 rounded-full h-2.5">
              <div
                className="bg-sky-500 h-2.5 rounded-full transition-all"
                style={{ width: `${job.progress}%` }}
              />
            </div>
            <p className="text-sm text-slate-300">{job.message}</p>

            {job.artifacts && job.artifacts.length > 0 && (
              <div className="pt-2 space-y-2">
                <div className="text-sm font-medium text-slate-400">Готовые файлы:</div>
                <div className="flex flex-wrap gap-3">
                  {job.artifacts.map((art) => (
                    <a
                      key={art.filename}
                      href={`/api/v1/jobs/${job.job_id}/download/${art.filename}`}
                      className="inline-flex items-center gap-2 bg-emerald-600 hover:bg-emerald-500 px-4 py-2 rounded-lg text-sm font-medium"
                    >
                      <Download className="w-4 h-4" /> {art.filename}
                    </a>
                  ))}
                </div>
              </div>
            )}
          </section>
        )}
      </div>
    </div>
  )
}
