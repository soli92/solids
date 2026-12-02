import * as React from "react";
import { Fab } from "@/components/ui/fab";
import type { Meta, StoryObj } from "@storybook/react";

const meta = {
  title: "SoliDS/UI/Fab",
  component: Fab,
  parameters: { layout: "centered" },
} satisfies Meta<typeof Fab>;

export default meta;

type Story = StoryObj<typeof Fab>;

export const Playground: Story = {
  args: {},
  render: (args) => <Fab {...args} />,
};
