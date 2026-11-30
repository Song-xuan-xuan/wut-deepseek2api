<template>
  <main class="main">
    <div class="page-head">
      <div>
        <h1>系统信息</h1>
        <p>版本、监听地址、熔断状态与本地 key</p>
      </div>
      <span class="hint-text">v{{ state.info?.version }}</span>
    </div>

    <section class="grid-2">
      <div class="panel">
        <div class="panel-head"><h2>服务</h2></div>
        <div class="panel-body">
          <div class="kv" style="grid-template-columns: 96px 1fr">
            <div class="k">版本</div>
            <div class="v">{{ state.info?.version }}</div>
            <div class="k">监听</div>
            <div class="v">{{ state.info?.listen }}</div>
            <div class="k">上游</div>
            <div class="v">{{ state.info?.upstream }}</div>
            <div class="k">本地 key</div>
            <div class="v">{{ state.info?.client_api_key }}</div>
            <div class="k">输出上限</div>
            <div class="v">
              {{ state.info?.limits?.max_tokens_cap ?? state.info?.max_tokens_cap }}
            </div>
            <div class="k">请求体上限</div>
            <div class="v">
              {{ formatMb(state.info?.limits?.max_body_bytes) }}
            </div>
            <div class="k">配置文件</div>
            <div class="v">{{ state.info?.config_path }}</div>
            <div class="k">数据库</div>
            <div class="v">{{ state.info?.usage?.db_path }}</div>
            <div class="k">仓库</div>
            <div class="v">
              <a class="repo-link" :href="state.info?.repo_url" target="_blank" rel="noreferrer">
                <svg viewBox="0 0 16 16" width="15" height="15" aria-hidden="true" fill="currentColor">
                  <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38
                           0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13
                           -.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66
                           .07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15
                           -.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82a7.4 7.4 0 0 1 2-.27c.68 0
                           1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82
                           2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01
                           2.2 0 .21.15.46.55.38A8.01 8.01 0 0 0 16 8c0-4.42-3.58-8-8-8Z"/>
                </svg>
                Song-xuan-xuan/wut-deepseek2api
              </a>
            </div>
          </div>
        </div>
      </div>

      <div class="panel">
        <div class="panel-head"><h2>熔断与网络</h2></div>
        <div class="panel-body">
          <div class="kv" style="grid-template-columns: 96px 1fr">
            <div class="k">状态</div>
            <div class="v plain" :class="state.circuit?.open ? 'warn' : 'ok'">
              {{ state.circuit?.open ? `冷却 ${state.circuit.remaining_seconds}s` : '正常' }}
            </div>
            <div class="k">连续失败</div>
            <div class="v">{{ state.circuit?.consecutive_failures ?? 0 }}</div>
            <div class="k">触发阈值</div>
            <div class="v">{{ state.circuit?.threshold }} 次</div>
            <div class="k">冷却时长</div>
            <div class="v">{{ state.circuit?.cooldown_seconds }}s</div>
            <div class="k">已隔离模型</div>
            <div class="v">
              <template v-if="blockedModels.length">
                <span v-for="(item, i) in blockedModels" :key="item.model" class="warn">
                  {{ item.model }}（{{ Math.round(item.seconds / 60) }} 分钟后恢复）<template v-if="i < blockedModels.length - 1">、</template>
                </span>
              </template>
              <span v-else class="muted">无</span>
            </div>
            <div class="k">统计库</div>
            <div class="v">
              <span v-if="state.info?.usage?.available" class="ok">正常 · {{ state.info.usage.db_path }}</span>
              <span v-else class="bad">不可用（{{ state.info?.usage?.last_error || '未知' }}）</span>
              <div v-if="state.info?.usage?.recovered_from" class="muted small">
                曾损坏并已重建空库，旧文件：{{ state.info.usage.recovered_from }}
              </div>
            </div>
            <div class="k">健康检查</div>
            <div class="v"><a href="/health" target="_blank" rel="noreferrer">/health</a></div>
            <div class="k">接口文档</div>
            <div class="v"><a href="/docs" target="_blank" rel="noreferrer">/docs</a></div>
          </div>
        </div>
      </div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <h2>运行时限制</h2>
        <span class="hint">热加载 · 保存后立刻生效，不用重启、不用重建镜像</span>
      </div>
      <div class="panel-body">
        <div class="row" style="align-items: flex-end">
          <div class="field">
            <label>请求体上限（MB）</label>
            <div class="row" style="gap: 6px">
              <input
                v-model.number="bodyMb"
                class="input mono"
                type="number"
                min="0.001"
                step="1"
                style="width: 120px"
              />
              <span class="hint-text mono">≈ {{ bodyBytes }}</span>
            </div>
          </div>
          <div class="field">
            <label>输出上限（tokens）</label>
            <input
              v-model.number="tokensCap"
              class="input mono"
              type="number"
              min="16"
              step="1024"
              style="width: 140px"
            />
          </div>
          <button class="btn primary" :disabled="saving" @click="saveLimits">
            {{ saving ? '保存中…' : '保存并立即生效' }}
          </button>
          <button class="btn ghost" :disabled="saving || !limitsMeta?.defaults" @click="resetLimits">
            恢复默认
          </button>
        </div>

        <div class="kv" style="grid-template-columns: 96px 1fr; margin-top: 14px">
          <div class="k">实际文件</div>
          <div class="v">{{ limitsMeta?.path || state.info?.limits_path }}</div>
          <div class="k">生效方式</div>
          <div class="v plain">
            <span class="ok">热加载</span>
            <span class="muted"> · 改这个文件或点上面的按钮都用不重启</span>
          </div>
        </div>

        <p class="hint-text" style="margin: 12px 0 0">
          请求体上限只用来兜住失控客户端（整个 body 会被读进内存），
          <b>真正的墙是上游的 ~1M token 窗口</b>：中文散文约 3.2MB、代码约 3.9MB 就吃满了，
          再往上调字节数不会让模型多读一个 token。
        </p>
      </div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <h2>浏览器端 API Key</h2>
        <span class="hint">只是本浏览器调用面板接口时带的凭证</span>
      </div>
      <div class="panel-body">
        <p class="hint-text" style="margin: 0 0 10px">
          面板的请求要带 <code>Authorization</code> 头。从本机打开（{{
            state.info?.listen
          }}）时服务端直接放行，<b>这一栏用不到</b>；
          只有你从<b>别的设备</b>（手机 / 另一台电脑，用局域网 IP 或域名访问）打开面板时，
          才需要填这里，值必须是 <code>config.json</code> 里的 <code>client_api_key</code>。
        </p>
        <div class="row">
          <input v-model="key" class="input mono" style="max-width: 360px" />
          <button class="btn" @click="saveKey">保存到浏览器</button>
          <span class="hint-text">
            状态：<b>{{ state.info?.panel_key_needed ? '当前不是本机访问，需要填' : '当前是本机访问，不需要填' }}</b>
          </span>
        </div>
      </div>
    </section>

    <section class="panel">
      <div class="panel-head">
        <h2>常用命令</h2>
        <span class="hint">点右侧复制</span>
      </div>
      <div class="panel-body">
        <div class="kv" style="grid-template-columns: 140px 1fr auto">
          <template v-for="cmd in commands" :key="cmd.key">
            <div class="k">{{ cmd.key }}</div>
            <div class="v">{{ cmd.value }}</div>
            <button class="btn sm ghost" @click="copy(cmd.value)">复制</button>
          </template>
        </div>
      </div>
    </section>
  </main>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { api, getApiKey } from '../api'
import { useSystemStore } from '../stores/system'
import { useUi } from '../stores/ui'

const { state } = useSystemStore()
const { toast, setApiKey } = useUi()
const key = ref(getApiKey())
const blockedModels = computed(() =>
  Object.entries(state.info?.model_guard?.blocked || {}).map(([model, seconds]) => ({ model, seconds })),
)

// ---- 运行时限制（data/limits.json，热加载）
const bodyMb = ref(null)
const tokensCap = ref(null)
const saving = ref(false)
const limitsMeta = ref(null)

const bodyBytes = computed(() => {
  const bytes = Math.round(Number(bodyMb.value || 0) * 1024 * 1024)
  if (!Number.isFinite(bytes) || bytes <= 0) return '—'
  return `${bytes.toLocaleString()} 字节`
})

function formatMb(bytes) {
  if (!bytes) return '—'
  const mb = bytes / 1024 / 1024
  return mb >= 1 ? `${+mb.toFixed(mb >= 10 ? 0 : 2)} MB` : `${bytes} 字节`
}

function applyLimits(payload) {
  if (!payload?.limits) return
  limitsMeta.value = payload
  bodyMb.value = +(payload.limits.max_body_bytes / 1024 / 1024).toFixed(3)
  tokensCap.value = payload.limits.max_tokens_cap
}

async function loadLimits() {
  const resp = await api.limits()
  if (resp.ok) return applyLimits(resp.data)
  // 接口拿不到时退回 /api/system/info 里带的值（老版本后端）
  if (state.info?.limits) {
    applyLimits({ limits: state.info.limits, path: state.info.limits_path })
  }
}

async function saveLimits() {
  const bytes = Math.round(Number(bodyMb.value) * 1024 * 1024)
  const cap = Math.round(Number(tokensCap.value))
  if (!Number.isFinite(bytes) || bytes < 1024) return toast('请求体上限至少 1KB', 'error')
  if (!Number.isFinite(cap) || cap < 16) return toast('输出上限至少 16', 'error')

  saving.value = true
  const resp = await api.saveLimits({ max_body_bytes: bytes, max_tokens_cap: cap })
  saving.value = false
  if (!resp.ok) return toast(resp.error, 'error')
  applyLimits({ ...resp.data, defaults: limitsMeta.value?.defaults })
  toast('已生效，无需重启', 'success')
}

async function resetLimits() {
  const defaults = limitsMeta.value?.defaults
  if (!defaults) return toast('默认值不可用', 'error')
  bodyMb.value = +(defaults.max_body_bytes / 1024 / 1024).toFixed(3)
  tokensCap.value = defaults.max_tokens_cap
  return saveLimits()
}

onMounted(loadLimits)

const commands = [
  { key: '启动', value: '.venv/bin/python -m app' },
  { key: '停止', value: 'lsof -ti:8787 | xargs kill' },
  { key: '自检', value: "curl --noproxy '*' -s 127.0.0.1:8787/health" },
  { key: '手动续期', value: "curl -X POST 127.0.0.1:8787/api/auth/refresh" },
  { key: '重建前端', value: 'cd web && npm run build' },
  { key: 'Docker 启动', value: 'docker compose up -d --build' },
]

async function copy(text) {
  try {
    await navigator.clipboard.writeText(text)
    toast('已复制', 'success')
  } catch {
    toast('复制失败', 'error')
  }
}

function saveKey() {
  setApiKey(key.value.trim())
  toast('已保存到浏览器', 'success')
}
</script>
