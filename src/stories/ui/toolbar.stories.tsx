import * as React from "react";
import { Toolbar } from "@/components/ui/toolbar";
import type { Meta, StoryObj } from "@storybook/react";

const meta = {
  title: "SoliDS/UI/Toolbar",
  component: Toolbar,
  parameters: { layout: "centered" },
} satisfies Meta<typeof Toolbar>;

export default meta;

type Story = StoryObj<typeof Toolbar>;

export const Playground: Story = {
  args: {},
  render: (args) => <Toolbar {...args} />,
};
