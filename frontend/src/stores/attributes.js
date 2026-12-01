import { computed, ref } from 'vue'

import { getEnabledAttributes } from '@/api/system'
import { ATTRIBUTE_TYPE_LABELS } from '@/constants/attributes'

const records = ref([])
const loading = ref(false)
const channel =
  typeof BroadcastChannel === 'undefined'
    ? null
    : new BroadcastChannel('cpabe-attribute-dictionary')

if (channel) {
  channel.onmessage = () => {
    refreshAttributeOptions().catch(() => {})
  }
}

async function refreshAttributeOptions() {
  loading.value = true
  try {
    records.value = await getEnabledAttributes()
    return records.value
  } finally {
    loading.value = false
  }
}

function valuesByType(type) {
  return records.value
    .filter((record) => record.attribute_type === type)
    .map((record) => record.attribute_value)
}

async function notifyAttributeDictionaryChanged() {
  await refreshAttributeOptions()
  channel?.postMessage({ type: 'attribute-dictionary-updated' })
}

const optionsByType = computed(() =>
  Object.fromEntries(
    Object.keys(ATTRIBUTE_TYPE_LABELS).map((type) => [type, valuesByType(type)]),
  ),
)

export function useAttributeDictionary() {
  return {
    records,
    loading,
    optionsByType,
    valuesByType,
    refreshAttributeOptions,
    notifyAttributeDictionaryChanged,
  }
}
