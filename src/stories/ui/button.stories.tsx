import * as React from "react";
import { Button } from "@/components/ui/button";
import type { Meta, StoryObj } from "@storybook/react";

const meta = {
  title: "SoliDS/UI/Button",
  component: Button,
  parameters: { layout: "centered" },
  argTypes: {
    children: { control: "text" },
    variant: { control: "select", options: ["default", "secondary", "tonal", "elevated", "outline", "ghost", "link", "destructive"] },
    size: { control: "select", options: ["xs", "sm", "default", "lg", "xl", "2xl", "icon-xs", "icon-sm", "icon", "icon-lg"] },
    shape: { control: "inline-radio", options: ["round", "square"] },
    disabled: { control: "boolean" },
  },
} satisfies Meta<typeof Button>;

export default meta;

type Story = StoryObj<typeof Button>;

export const Playground: Story = {
  args: { children: "Pulsante", variant: "default", size: "default", shape: "round", disabled: false },
  render: (args: { children?: React.ReactNode } & Record<string, unknown>) => <Button {...args}>{args.children}</Button>,
};
