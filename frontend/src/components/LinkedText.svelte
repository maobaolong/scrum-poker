<script lang="ts">
  import { linkParts } from "../lib/links";

  // Plain text with its web addresses as links that open in a new tab (issue #56).
  let { text }: { text: string } = $props();
  const parts = $derived(linkParts(text));
</script>

{#each parts as part, i (i)}{#if part.href}<a href={part.href} target="_blank" rel="noopener noreferrer"
      >{part.text}</a
    >{:else}{part.text}{/if}{/each}
