/* Main. First-fit allocation in a circular list of heap blocks. */
typedef struct Block Block;
struct Block {
    Block *prev, *next;
    int used, size;
};
Block *heap;
void split_block(Block *, int);

void *allocate_data(int size) {
    Block *block;
    if (size < 0)
        return 0;
    size = ((unsigned)size + 7) & ~7u;
    for (block = heap->next; block != heap; block = block->next) {
        if (block->used != 1 && block->size >= size) {
            /* Leave small tails in the allocated block. */
            if (block->size - size > 48)
                split_block(block, size);
            break;
        }
    }
    if (block == heap)
        return 0;
    block->used = 1;
    return block + 1;
}

void split_block(Block *block, int size) {
    Block *rest = (Block *)((char *)block + size + sizeof(Block));
    rest->prev = block;
    rest->next = block->next;
    rest->used = 0;
    rest->size = block->size - size - sizeof(Block);
    block->next->prev = rest;
    block->next = rest;
    block->size = size;
    if (block == heap->prev)
        heap->prev = rest;
}
