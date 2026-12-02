import * as React from "react";
import { Button } from "@/components/ui/button";
import { Toast, ToastAction, ToastDescription, ToastProvider, ToastTitle, ToastViewport } from "@/components/ui/toast";
import type { Meta, StoryObj } from "@storybook/react";

const meta = { title: "SoliDS/UI/Toast", parameters: { layout: "centered" } } satisfies Meta;
export default meta;

/* Radix Toast needs a Provider and a Viewport (it portals into it), even for a static toast:
   the viewport is made static here so the toast sits in the page. */
export const Statico: StoryObj = {
  render: () => (
    <ToastProvider>
    <div className="w-[380px] space-y-4">
      <Toast open duration={Infinity}>
        <div className="grid gap-1">
          <ToastTitle>Notifica</ToastTitle>
          <ToastDescription>Messaggio di esempio (il Toaster gestisce lo stack in app).</ToastDescription>
        </div>
        <ToastAction altText="Ok">Ok</ToastAction>
      </Toast>
      <p className="text-xs text-muted-foreground">Vedi anche la story Toaster per il flusso con hook.</p>
    </div>
    <ToastViewport className="static max-w-[380px] p-0" />
    </ToastProvider>
  ),
};
