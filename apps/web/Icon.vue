<script setup lang="ts">
defineProps<{name:string}>()
const paths:Record<string,string>={
  down:'M6 9l6 6 6-6',
  source:'M14 3h7v7 M21 3L10 14 M10 5H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5',
  definitions:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  labels:'M3 3h9l10 10-9 9L3 12z M8 7a1 1 0 1 1-1 1',
  profiles:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0 M12 6v6l4 2',
  thresholds:'M3 20h18 M5 16v-4 M12 16V4 M19 16V8',
  rules:'M4 6l2 2 4-5 M13 6h8 M4 16l2 2 4-5 M13 16h8',
  models:'M12 2l9 5v10l-9 5-9-5V7z M3 7l9 5 9-5 M12 12v10',
  skills:'M9 3a6 6 0 1 0 3 11l7 7 3-3-7-7A6 6 0 0 0 9 3z M7 8h4 M9 6v4',
  jira:'M3 7h18v13H3z M8 7V4h8v3 M3 12h18 M10 12v2h4v-2',
  retention:'M3 4h18v5H3z M5 9v11h14V9 M10 13h4',
  reference:'M3 8a5 5 0 1 0 10 0 5 5 0 0 0-10 0 M12 12l9 9 M16 16l3-3',
  runs:'M3 5h18v12H3z M8 21h8 M12 17v4 M10 8.5l4 2.5-4 2.5z',
  catalog:'M3 4h5v16H3z M8 4h5v16H8z M14 5l4-1 4 15-4 1z M4 8h3 M9 15h3',
  drafts:'M12 4H5a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h13a2 2 0 0 0 2-2v-7 M17 3a2.83 2.83 0 0 1 4 4L11 17l-5 1 1-5z M15 5l4 4',
  users:'M15 20v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M12 7.5a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0 M16 4.3a3.5 3.5 0 0 1 0 6.5 M18 14a4 4 0 0 1 4 4v2',
  settings:'M3 6h3m4 0h11 M3 12h11m4 0h3 M3 18h5m4 0h9 M10 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0 M18 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0 M12 18a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
  records:'M4 6a8 3 0 0 0 16 0 8 3 0 0 0-16 0v12a8 3 0 0 0 16 0V6 M4 12a8 3 0 0 0 16 0',
  service:'M2 12h5l3-9 4 18 3-9h5',
  profile:'M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0 M4 21v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v1',
  logout:'M10 4H4v16h6 M9 12h12m-5-5 5 5-5 5',
  left:'M14 6l-6 6 6 6',
  right:'M10 6l6 6-6 6',
  search:'M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 0 1 15 0 M16 16l5 5',
  agent:'M10 3c1.5 6.5 2 7 8 9-6 1.5-6.5 2.5-8 9-1.5-6.5-2-7.5-8-9 6-2 6.5-2.5 8-9z M19 2v6m-3-3h6 M19 17v4m-2-2h4',
  report:'M3 3v18h18 M8 15v-4 M13 15V5 M18 15V8',
  send:'M4 12h16m-7-7 7 7-7 7',
  close:'M6 6l12 12M6 18 18 6',
  check:'M4 12l5 5 11-11',
  plus:'M5 12h14 M12 5v14',
  chat:'M4 4h16a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1H9l-6 4V5a1 1 0 0 1 1-1 M8 9h8m-8 4h5'
}
</script>
<template>
<svg aria-hidden="true" class="icon" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path :d="paths[name]"/></svg>
</template>
