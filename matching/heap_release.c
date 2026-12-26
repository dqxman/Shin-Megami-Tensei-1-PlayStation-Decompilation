/* Main. Heap initialization, release and adjacent free-block merging. */
typedef struct Block Block;
struct Block {
    Block *prev, *next;
    int used, size;
};
Block *heap;
void merge(Block *);

void heap_init(Block *first, int size) {
    /* The sentinel keeps its size field. Only the first block gets a capacity. */
    heap->prev = first;
    heap->next = first;
    heap->used = -999;
    heap->next->prev = heap;
    heap->next->next = heap;
    heap->next->used = 0;
    heap->next->size = size;
}

void release(void *data) {
    Block *block;
    if (data) {
        block = (Block *)data - 1;
        if (block->used == 1) {
            block->used = 0;
            /* Merge right first, then try the preceding block. */
            merge(block);
            merge(block->prev);
        }
    }
}

void merge(Block *block) {
    if (block->used == 0 && block->next->used == 0) {
        block->size += sizeof(Block) + block->next->size;
        block->next->next->prev = block;
        block->next = block->next->next;
    }
}
