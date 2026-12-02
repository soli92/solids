import * as React from "react";
import { NavigationBar } from "@/components/ui/navigation-bar";
import type { Meta, StoryObj } from "@storybook/react";

const meta = {
  title: "SoliDS/UI/Navigation Bar",
  component: NavigationBar,
  parameters: { layout: "centered" },
} satisfies Meta<typeof NavigationBar>;

export default meta;

type Story = StoryObj<typeof NavigationBar>;

export const Playground: Story = {
  args: {},
  render: (args) => <NavigationBar {...args} />,
};
