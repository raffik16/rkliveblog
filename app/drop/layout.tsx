import { genPageMetadata } from 'app/seo'

export const metadata = genPageMetadata({
  title: 'Bite Size: heavy dubstep on the Pocket Synth',
  description:
    "A heavy dubstep track played live in your browser by code: wobble, growl and screech basses, half-time drums and a drop, on the Pocket Synth's engine.",
  image: '/static/images/og/bite-size-dubstep-web-audio.jpg',
  path: '/drop',
})

export default function DropLayout({ children }: { children: React.ReactNode }) {
  // No frame: the instrument sizes itself to the window (see .stage in drop.module.css)
  return children
}
