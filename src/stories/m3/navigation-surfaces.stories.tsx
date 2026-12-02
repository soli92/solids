import * as React from "react"
import type { Meta, StoryObj } from "@storybook/react"
import { Home, Search, Library, Settings, Menu, Plus, Inbox, Info, CircleAlert } from "lucide-react"

import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs"
import { NavigationBar, NavigationBarItem } from "@/components/ui/navigation-bar"
import { NavigationRail, NavigationRailItem } from "@/components/ui/navigation-rail"
import { Card, CardHeader, CardTitle, CardDescription, CardContent, CardFooter } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Alert, AlertTitle, AlertDescription } from "@/components/ui/alert"
import { Accordion, AccordionItem, AccordionTrigger, AccordionContent } from "@/components/ui/accordion"
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell, TableCaption } from "@/components/ui/table"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import { Button } from "@/components/ui/button"
import {
  Pagination, PaginationContent, PaginationItem, PaginationLink, PaginationNext, PaginationPrevious, PaginationEllipsis,
} from "@/components/ui/pagination"
import {
  Breadcrumb, BreadcrumbList, BreadcrumbItem, BreadcrumbLink, BreadcrumbPage, BreadcrumbSeparator,
} from "@/components/ui/breadcrumb"
import { Calendar } from "@/components/ui/calendar"
import {
  Sidebar, SidebarContent, SidebarGroup, SidebarGroupLabel, SidebarMenu, SidebarMenuItem,
  SidebarMenuButton, SidebarProvider,
} from "@/components/ui/sidebar"
import { Kbd } from "@/components/ui/kbd"
import { Separator } from "@/components/ui/separator"
import { Skeleton } from "@/components/ui/skeleton"

const meta = {
  title: "SoliDS/M3/Navigation & surfaces",
  parameters: { layout: "padded" },
} satisfies Meta

export default meta
type Story = StoryObj

const Section = ({ title, children }: { title: string; children: React.ReactNode }) => (
  <section className="mb-8 flex flex-col gap-3">
    <h3 className="sd-type-title-medium text-on-surface">{title}</h3>
    {children}
  </section>
)

const TabsDemo = ({ variant }: { variant: "primary" | "secondary" | "segmented" }) => (
  <Tabs defaultValue="a" className="w-full max-w-md">
    <TabsList variant={variant}>
      <TabsTrigger value="a">Overview</TabsTrigger>
      <TabsTrigger value="b">Activity</TabsTrigger>
      <TabsTrigger value="c" disabled>Disabled</TabsTrigger>
    </TabsList>
    <TabsContent value="a">Contenuto Overview</TabsContent>
    <TabsContent value="b">Contenuto Activity</TabsContent>
  </Tabs>
)

export const Tabbing: Story = {
  name: "Tabs",
  render: () => (
    <>
      {(["primary", "secondary", "segmented"] as const).map((v) => (
        <Section key={v} title={`variant="${v}"`}><TabsDemo variant={v} /></Section>
      ))}
    </>
  ),
}

const items = [
  { label: "Home", icon: <Home />, badge: undefined },
  { label: "Search", icon: <Search />, badge: true },
  { label: "Inbox", icon: <Inbox />, badge: 3 },
  { label: "Library", icon: <Library />, badge: undefined },
]

export const NavBarAndRail: Story = {
  name: "Navigation bar & rail",
  render: () => {
    const [active, setActive] = React.useState(0)
    return (
      <>
        {(["stacked", "horizontal"] as const).map((layout) => (
          <Section key={layout} title={`NavigationBar layout="${layout}"`}>
            <NavigationBar layout={layout} aria-label={`Bar ${layout}`} className="max-w-md">
              {items.map((it, i) => (
                <NavigationBarItem
                  key={it.label}
                  icon={it.icon}
                  label={it.label}
                  badge={it.badge}
                  active={active === i}
                  onClick={() => setActive(i)}
                />
              ))}
            </NavigationBar>
          </Section>
        ))}
        <div className="flex gap-8">
          <Section title="NavigationRail">
            <NavigationRail aria-label="Rail" header={<Button size="icon" aria-label="Menu" variant="ghost"><Menu /></Button>} className="h-[420px] rounded-corner-md">
              {items.map((it, i) => (
                <NavigationRailItem key={it.label} icon={it.icon} label={it.label} badge={it.badge} active={active === i} onClick={() => setActive(i)} />
              ))}
            </NavigationRail>
          </Section>
          <Section title="NavigationRail expanded">
            <NavigationRail expanded aria-label="Rail expanded" header={<Button><Plus /> Compose</Button>} className="h-[420px] rounded-corner-md">
              {items.map((it, i) => (
                <NavigationRailItem key={it.label} icon={it.icon} label={it.label} badge={it.badge} active={active === i} onClick={() => setActive(i)} />
              ))}
            </NavigationRail>
          </Section>
        </div>
      </>
    )
  },
}

export const Cards: Story = {
  render: () => (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
      {(["outlined", "elevated", "filled"] as const).map((v) => (
        <Card key={v} variant={v}>
          <CardHeader>
            <CardTitle>{v}</CardTitle>
            <CardDescription>Card variant {v}</CardDescription>
          </CardHeader>
          <CardContent>Body medium content.</CardContent>
          <CardFooter><Button size="sm" variant="outline">Action</Button></CardFooter>
        </Card>
      ))}
      <Card
        variant="elevated"
        role="button"
        tabIndex={0}
        className="state-layer focus-ring cursor-pointer"
      >
        <CardHeader>
          <CardTitle>Interattiva</CardTitle>
          <CardDescription>state-layer + focus-ring</CardDescription>
        </CardHeader>
      </Card>
    </div>
  ),
}

export const Badges: Story = {
  render: () => (
    <div className="flex flex-wrap items-center gap-3">
      <Badge>Default</Badge>
      <Badge variant="secondary">Secondary</Badge>
      <Badge variant="destructive">Destructive</Badge>
      <Badge variant="outline">Outline</Badge>
      <Badge variant="count">3</Badge>
      <Badge variant="dot" aria-label="Nuove notifiche" />
    </div>
  ),
}

export const Alerts: Story = {
  render: () => (
    <div className="flex max-w-lg flex-col gap-3">
      <Alert>
        <Info className="size-4" />
        <AlertTitle>Heads up</AlertTitle>
        <AlertDescription>Messaggio informativo.</AlertDescription>
      </Alert>
      <Alert variant="destructive">
        <CircleAlert className="size-4" />
        <AlertTitle>Errore</AlertTitle>
        <AlertDescription>Qualcosa e andato storto.</AlertDescription>
      </Alert>
    </div>
  ),
}

export const Accordions: Story = {
  render: () => (
    <Accordion type="single" collapsible className="max-w-md">
      {["Uno", "Due", "Tre"].map((t) => (
        <AccordionItem key={t} value={t}>
          <AccordionTrigger>{t}</AccordionTrigger>
          <AccordionContent>Contenuto della sezione {t}.</AccordionContent>
        </AccordionItem>
      ))}
    </Accordion>
  ),
}

export const Tables: Story = {
  render: () => (
    <Table className="max-w-xl">
      <TableCaption>Elenco di esempio</TableCaption>
      <TableHeader>
        <TableRow><TableHead>Nome</TableHead><TableHead>Ruolo</TableHead><TableHead>Stato</TableHead></TableRow>
      </TableHeader>
      <TableBody>
        <TableRow><TableCell>Ada</TableCell><TableCell>Dev</TableCell><TableCell><Badge>Attiva</Badge></TableCell></TableRow>
        <TableRow data-state="selected"><TableCell>Linus</TableCell><TableCell>Ops</TableCell><TableCell><Badge variant="secondary">Selezionato</Badge></TableCell></TableRow>
        <TableRow><TableCell>Grace</TableCell><TableCell>Lead</TableCell><TableCell><Badge variant="outline">Ferie</Badge></TableCell></TableRow>
      </TableBody>
    </Table>
  ),
}

export const AvatarsAndMisc: Story = {
  name: "Avatar, kbd, separator, skeleton",
  render: () => (
    <div className="flex flex-col gap-4">
      <div className="flex items-center gap-3">
        <Avatar><AvatarFallback>SO</AvatarFallback></Avatar>
        <Avatar><AvatarFallback>AB</AvatarFallback></Avatar>
        <Kbd>Ctrl</Kbd><Kbd>K</Kbd>
      </div>
      <Separator className="max-w-xs" />
      <div className="flex max-w-xs flex-col gap-2">
        <Skeleton className="h-4 w-full" />
        <Skeleton className="h-4 w-2/3" />
      </div>
    </div>
  ),
}

export const SidebarShort: Story = {
  name: "Sidebar",
  parameters: { layout: "fullscreen" },
  render: () => (
    <SidebarProvider className="min-h-[360px]" style={{ ["--sidebar-width" as string]: "16rem" }}>
      <Sidebar collapsible="none" className="relative h-[360px]">
        <SidebarContent>
          <SidebarGroup>
            <SidebarGroupLabel>Workspace</SidebarGroupLabel>
            <SidebarMenu>
              {items.slice(0, 3).map((it, i) => (
                <SidebarMenuItem key={it.label}>
                  <SidebarMenuButton isActive={i === 0}>{it.icon}<span>{it.label}</span></SidebarMenuButton>
                </SidebarMenuItem>
              ))}
            </SidebarMenu>
          </SidebarGroup>
        </SidebarContent>
      </Sidebar>
    </SidebarProvider>
  ),
}

export const PaginationAndBreadcrumb: Story = {
  render: () => (
    <div className="flex flex-col gap-6">
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem><BreadcrumbLink href="#">Home</BreadcrumbLink></BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem><BreadcrumbLink href="#">Libreria</BreadcrumbLink></BreadcrumbItem>
          <BreadcrumbSeparator />
          <BreadcrumbItem><BreadcrumbPage>Pagina</BreadcrumbPage></BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>
      <Pagination>
        <PaginationContent>
          <PaginationItem><PaginationPrevious href="#" /></PaginationItem>
          <PaginationItem><PaginationLink href="#">1</PaginationLink></PaginationItem>
          <PaginationItem><PaginationLink href="#" isActive>2</PaginationLink></PaginationItem>
          <PaginationItem><PaginationLink href="#">3</PaginationLink></PaginationItem>
          <PaginationItem><PaginationEllipsis /></PaginationItem>
          <PaginationItem><PaginationNext href="#" /></PaginationItem>
        </PaginationContent>
      </Pagination>
    </div>
  ),
}

export const CalendarDemo: Story = {
  name: "Calendar",
  render: () => {
    const [date, setDate] = React.useState<Date | undefined>(new Date())
    return <Calendar mode="single" selected={date} onSelect={setDate} className="rounded-corner-md border border-outline-variant" />
  },
}
