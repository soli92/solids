import * as React from "react";
import type { Meta, StoryObj } from "@storybook/react";
import { Bell, Copy, Settings, Trash2, User } from "lucide-react";
import { toast as sonnerToast } from "sonner";

import { Button } from "@/components/ui/button";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
  CommandShortcut,
} from "@/components/ui/command";
import {
  ContextMenu,
  ContextMenuCheckboxItem,
  ContextMenuContent,
  ContextMenuItem,
  ContextMenuLabel,
  ContextMenuSeparator,
  ContextMenuShortcut,
  ContextMenuSub,
  ContextMenuSubContent,
  ContextMenuSubTrigger,
  ContextMenuTrigger,
} from "@/components/ui/context-menu";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  Drawer,
  DrawerContent,
  DrawerDescription,
  DrawerFooter,
  DrawerHeader,
  DrawerTitle,
  DrawerTrigger,
} from "@/components/ui/drawer";
import {
  DropdownMenu,
  DropdownMenuCheckboxItem,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuShortcut,
  DropdownMenuSub,
  DropdownMenuSubContent,
  DropdownMenuSubTrigger,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  HoverCard,
  HoverCardContent,
  HoverCardTrigger,
} from "@/components/ui/hover-card";
import {
  Menubar,
  MenubarContent,
  MenubarItem,
  MenubarMenu,
  MenubarSeparator,
  MenubarShortcut,
  MenubarTrigger,
} from "@/components/ui/menubar";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { Toaster } from "@/components/ui/sonner";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { Toast, ToastAction, ToastClose, ToastDescription, ToastProvider, ToastTitle, ToastViewport } from "@/components/ui/toast";

const meta = {
  title: "SoliDS/M3/Overlays",
  parameters: { layout: "centered" },
} satisfies Meta;
export default meta;
type Story = StoryObj;

export const Dialogs: Story = {
  render: () => (
    <div className="flex flex-wrap gap-4">
      <Dialog>
        <DialogTrigger asChild>
          <Button variant="outline">Dialog</Button>
        </DialogTrigger>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Modifica profilo</DialogTitle>
            <DialogDescription>
              Contenitore surface-container-high, raggio corner extra-large (28 nel tema default; i temi nominati possono ridefinire la scala), scrim al 32%.
            </DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="ghost">Annulla</Button>
            <Button>Salva</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
      <AlertDialog>
        <AlertDialogTrigger asChild>
          <Button variant="outline">Alert dialog</Button>
        </AlertDialogTrigger>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Eliminare l&apos;elemento?</AlertDialogTitle>
            <AlertDialogDescription>
              L&apos;azione non puo essere annullata.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Annulla</AlertDialogCancel>
            <AlertDialogAction>Elimina</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  ),
};

export const Sheets: Story = {
  render: () => (
    <div className="flex flex-wrap gap-4">
      {(["top", "right", "bottom", "left"] as const).map((side) => (
        <Sheet key={side}>
          <SheetTrigger asChild>
            <Button variant="outline">{side}</Button>
          </SheetTrigger>
          <SheetContent side={side} handle={side === "bottom"}>
            <SheetHeader>
              <SheetTitle>Sheet {side}</SheetTitle>
              <SheetDescription>
                Surface-container-low, raggio sul lato interno.
              </SheetDescription>
            </SheetHeader>
            <SheetFooter className="mt-6">
              <Button>Applica</Button>
            </SheetFooter>
          </SheetContent>
        </Sheet>
      ))}
    </div>
  ),
};

export const BottomDrawer: Story = {
  render: () => (
    <Drawer>
      <DrawerTrigger asChild>
        <Button variant="outline">Drawer</Button>
      </DrawerTrigger>
      <DrawerContent>
        <DrawerHeader>
          <DrawerTitle>Bottom sheet</DrawerTitle>
          <DrawerDescription>Trascina la maniglia per chiudere.</DrawerDescription>
        </DrawerHeader>
        <DrawerFooter>
          <Button>Conferma</Button>
        </DrawerFooter>
      </DrawerContent>
    </Drawer>
  ),
};

export const PopoverAndHoverCard: Story = {
  render: () => (
    <div className="flex flex-wrap gap-4">
      <Popover>
        <PopoverTrigger asChild>
          <Button variant="outline">Popover</Button>
        </PopoverTrigger>
        <PopoverContent>
          Contenuto su surface-container, raggio 12, ombra elev2.
        </PopoverContent>
      </Popover>
      <HoverCard>
        <HoverCardTrigger asChild>
          <Button variant="ghost">Hover card</Button>
        </HoverCardTrigger>
        <HoverCardContent>
          Rich tooltip: anteprima al passaggio del mouse o al focus.
        </HoverCardContent>
      </HoverCard>
    </div>
  ),
};

export const Tooltips: Story = {
  render: () => (
    <TooltipProvider>
      <div className="flex gap-4">
        {(["top", "right", "bottom", "left"] as const).map((side) => (
          <Tooltip key={side}>
            <TooltipTrigger asChild>
              <Button variant="outline">{side}</Button>
            </TooltipTrigger>
            <TooltipContent side={side}>Tooltip plain</TooltipContent>
          </Tooltip>
        ))}
      </div>
    </TooltipProvider>
  ),
};

export const DropdownMenus: Story = {
  render: function Render() {
    const [bookmarks, setBookmarks] = React.useState(true);
    const [density, setDensity] = React.useState("comfortable");
    return (
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button variant="outline">Dropdown</Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent className="w-64">
          <DropdownMenuLabel>Account</DropdownMenuLabel>
          <DropdownMenuItem>
            <User /> Profilo <DropdownMenuShortcut>⇧P</DropdownMenuShortcut>
          </DropdownMenuItem>
          <DropdownMenuItem>
            <Settings /> Impostazioni
          </DropdownMenuItem>
          <DropdownMenuItem disabled>
            <Bell /> Notifiche (disabilitato)
          </DropdownMenuItem>
          <DropdownMenuSeparator />
          <DropdownMenuCheckboxItem checked={bookmarks} onCheckedChange={setBookmarks}>
            Mostra preferiti
          </DropdownMenuCheckboxItem>
          <DropdownMenuSeparator />
          <DropdownMenuRadioGroup value={density} onValueChange={setDensity}>
            <DropdownMenuRadioItem value="comfortable">Comoda</DropdownMenuRadioItem>
            <DropdownMenuRadioItem value="compact">Compatta</DropdownMenuRadioItem>
          </DropdownMenuRadioGroup>
          <DropdownMenuSeparator />
          <DropdownMenuSub>
            <DropdownMenuSubTrigger>Altro</DropdownMenuSubTrigger>
            <DropdownMenuSubContent>
              <DropdownMenuItem>Esporta</DropdownMenuItem>
              <DropdownMenuItem>Condividi</DropdownMenuItem>
            </DropdownMenuSubContent>
          </DropdownMenuSub>
          <DropdownMenuItem variant="destructive">
            <Trash2 /> Elimina
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    );
  },
};

export const ContextMenus: Story = {
  render: () => (
    <ContextMenu>
      <ContextMenuTrigger className="flex h-32 w-64 items-center justify-center rounded-corner-md border border-dashed border-outline sd-type-body-medium text-on-surface-variant">
        Clic destro qui
      </ContextMenuTrigger>
      <ContextMenuContent className="w-64">
        <ContextMenuLabel>Azioni</ContextMenuLabel>
        <ContextMenuItem>
          <Copy /> Copia <ContextMenuShortcut>⌘C</ContextMenuShortcut>
        </ContextMenuItem>
        <ContextMenuCheckboxItem checked>Mostra griglia</ContextMenuCheckboxItem>
        <ContextMenuSeparator />
        <ContextMenuSub>
          <ContextMenuSubTrigger>Altro</ContextMenuSubTrigger>
          <ContextMenuSubContent>
            <ContextMenuItem>Esporta</ContextMenuItem>
          </ContextMenuSubContent>
        </ContextMenuSub>
        <ContextMenuItem variant="destructive">
          <Trash2 /> Elimina
        </ContextMenuItem>
      </ContextMenuContent>
    </ContextMenu>
  ),
};

export const Menubars: Story = {
  render: () => (
    <Menubar>
      <MenubarMenu>
        <MenubarTrigger>File</MenubarTrigger>
        <MenubarContent>
          <MenubarItem>
            Nuovo <MenubarShortcut>⌘N</MenubarShortcut>
          </MenubarItem>
          <MenubarItem>Apri</MenubarItem>
          <MenubarSeparator />
          <MenubarItem disabled>Stampa</MenubarItem>
        </MenubarContent>
      </MenubarMenu>
      <MenubarMenu>
        <MenubarTrigger>Modifica</MenubarTrigger>
        <MenubarContent>
          <MenubarItem>Annulla</MenubarItem>
          <MenubarItem>Ripeti</MenubarItem>
        </MenubarContent>
      </MenubarMenu>
    </Menubar>
  ),
};

export const CommandPalette: Story = {
  render: () => (
    <Command className="w-96 rounded-corner-md shadow-md">
      <CommandInput placeholder="Cerca un comando..." />
      <CommandList>
        <CommandEmpty>Nessun risultato.</CommandEmpty>
        <CommandGroup heading="Suggerimenti">
          <CommandItem>
            <User /> Profilo <CommandShortcut>⌘P</CommandShortcut>
          </CommandItem>
          <CommandItem>
            <Settings /> Impostazioni
          </CommandItem>
        </CommandGroup>
        <CommandSeparator />
        <CommandGroup heading="Altro">
          <CommandItem disabled>Disabilitato</CommandItem>
        </CommandGroup>
      </CommandList>
    </Command>
  ),
};

export const Snackbars: Story = {
  render: () => (
    <div className="flex flex-col items-start gap-6">
      <div className="flex flex-wrap gap-4">
        <Button variant="outline" onClick={() => sonnerToast("Elemento salvato")}>
          Sonner
        </Button>
        <Button
          variant="outline"
          onClick={() =>
            sonnerToast("Elemento eliminato", {
              action: { label: "Annulla", onClick: () => {} },
            })
          }
        >
          Sonner con azione
        </Button>
        <Button variant="outline" onClick={() => sonnerToast.error("Operazione fallita")}>
          Sonner errore
        </Button>
        <Toaster />
      </div>
      <ToastProvider>
        <div className="flex flex-col gap-3">
          <Toast open className="relative">
            <ToastTitle>Messaggio inviato</ToastTitle>
            <ToastAction altText="Annulla">Annulla</ToastAction>
            <ToastClose />
          </Toast>
          <Toast open variant="destructive" className="relative">
            <div className="grid gap-1">
              <ToastTitle>Errore di rete</ToastTitle>
              <ToastDescription>Riprova tra qualche istante.</ToastDescription>
            </div>
            <ToastClose />
          </Toast>
        </div>
        <ToastViewport className="hidden" />
      </ToastProvider>
    </div>
  ),
};
